from rest_framework import viewsets, generics, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from .models import Event, EventRegistration
from .serializers import (
    EventSerializer, EventCreateUpdateSerializer, EventListSerializer, EventDetailSerializer,
    AddMessageSerializer,
    EventRegistrationSerializer, RegisterForEventSerializer, MyApplicationsSerializer,
    RegistrationListSerializer, ToggleEventActiveSerializer
)
from .permissions import (
    IsBoardMember, IsStudent, IsFacultyOrHOD, CanManageEvent, CanRegisterForEvent,
    IsTPOOrPrincipal, get_user_department, get_student_department, EligibilityChecker
)


# ============= EVENT VIEWSET =============

@extend_schema(tags=['Events'])
class EventViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing placement events.
    
    - GET /events/ : List all active events
    - GET /events/{id}/ : Retrieve event details
    - POST /events/create/ : Create new event (TPO/Principal only)
    - PUT /events/{id}/update/ : Update event (Event creator only)
    - PATCH /events/{id}/toggle-active/ : Activate/Deactivate event (Event creator only)
    - POST /events/{id}/add-message/ : Add announcement message (Event creator only)
    """
    
    permission_classes = [permissions.IsAuthenticated]
    queryset = Event.objects.none()
    filterset_fields = ['event_type', 'is_active']
    search_fields = ['title', 'description']
    ordering_fields = ['start_datetime', 'created_at']
    ordering = ['-start_datetime']
    
    def get_queryset(self):
        """Filter events based on user role and active status"""
        if getattr(self, 'swagger_fake_view', False):
            return Event.objects.none()

        user = self.request.user
        if not getattr(user, 'is_authenticated', False):
            return Event.objects.filter(is_active=True)

        # Board members see all events
        if getattr(user, 'role', None) == 'board_member':
            return Event.objects.all()
        
        # Other users see only active events
        return Event.objects.filter(is_active=True)
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'create':
            return EventCreateUpdateSerializer
        elif self.action == 'update' or self.action == 'partial_update':
            return EventCreateUpdateSerializer
        elif self.action == 'retrieve':
            return EventDetailSerializer
        elif self.action == 'list':
            return EventListSerializer
        return EventSerializer
    
    def get_permissions(self):
        """Set permissions based on action"""
        if self.action == 'create':
            # Only TPO/Principal can create events
            return [IsTPOOrPrincipal()]
        elif self.action in ['update', 'partial_update', 'toggle_active', 'add_message']:
            # Creator only (enforced in has_object_permission)
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated()]
    
    def perform_create(self, serializer):
        """Create event with current user as creator"""
        serializer.save(created_by=self.request.user)
    
    def perform_update(self, serializer):
        """Only creator can update"""
        if serializer.instance.created_by != self.request.user:
            raise PermissionDenied("Only the event creator can update this event")
        serializer.save()
    
    @extend_schema(
        summary="Toggle event active/inactive status",
        request=ToggleEventActiveSerializer,
        responses={200: EventDetailSerializer}
    )
    @action(detail=True, methods=['patch'])
    def toggle_active(self, request, pk=None):
        """Toggle event active/inactive status"""
        event = self.get_object()
        
        # Check permission
        if event.created_by != request.user:
            raise PermissionDenied("Only the event creator can toggle this event")
        
        serializer = ToggleEventActiveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        event.is_active = serializer.validated_data.get('is_active')
        if not event.is_active:
            event.inactive_message = serializer.validated_data.get('inactive_message', '')
        
        event.save()
        
        response_serializer = EventDetailSerializer(event)
        return Response(response_serializer.data, status=status.HTTP_200_OK)
    
    @extend_schema(
        summary="Add announcement message to event",
        request=AddMessageSerializer,
        responses={200: EventDetailSerializer}
    )
    @action(detail=True, methods=['post'])
    def add_message(self, request, pk=None):
        """Add timestamped message to event timeline"""
        event = self.get_object()
        
        # Check permission
        if event.created_by != request.user:
            raise PermissionDenied("Only the event creator can add messages")
        
        serializer = AddMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Add message with timestamp
        event.add_message(serializer.validated_data['message'])
        
        response_serializer = EventDetailSerializer(event)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


# ============= EVENT REGISTRATION VIEWS =============

@extend_schema(tags=['Event Registration'])
class ApplyForEventView(generics.CreateAPIView):
    """
    Apply/register for an event.
    
    POST /events/{id}/apply : Register student for event
    
    Validations:
    - Event must be active
    - Must be within registration deadline
    - Must meet eligibility criteria
    - No duplicate registrations
    """
    
    permission_classes = [IsStudent]
    serializer_class = RegisterForEventSerializer
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['event_id'] = self.kwargs['event_id']
        return context
    
    def create(self, request, *args, **kwargs):
        """Register student for event"""
        event_id = self.kwargs['event_id']
        serializer = self.get_serializer(data={'event_id': event_id})
        serializer.is_valid(raise_exception=True)
        
        registration = serializer.save()
        response_serializer = EventRegistrationSerializer(registration)
        
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(tags=['Event Registration'])
class EventRegistrationsView(generics.ListAPIView):
    """
    List students registered for an event.
    
    GET /events/{id}/registrations : List all registrations
    GET /events/{id}/registrations?department=CSE : Filter by department (Faculty/HOD only)
    
    Faculty/HOD can only see students from their department.
    """
    
    serializer_class = RegistrationListSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = EventRegistration.objects.none()
    filterset_fields = ['status']
    
    def get_queryset(self):
        """Get registrations for the event"""
        if getattr(self, 'swagger_fake_view', False):
            return EventRegistration.objects.none()

        event_id = self.kwargs.get('event_id')
        if event_id is None:
            return EventRegistration.objects.none()

        queryset = EventRegistration.objects.filter(
            event_id=event_id
        ).select_related('student', 'student__student_profile')
        
        # Faculty/HOD can only see students from their department
        if self.request.user.role in ['faculty', 'board_member']:
            user_department = get_user_department(self.request.user)
            
            if user_department:
                # Filter students by department
                queryset = queryset.filter(
                    Q(student__student_profile__department__iexact=str(user_department)) |
                    Q(student__student_profile__department__iexact=str(user_department).lower())
                )
        
        return queryset.order_by('-applied_at')
    
    @extend_schema(
        parameters=[
            OpenApiParameter(
                'department',
                OpenApiTypes.STR,
                description='Filter registrations by department (Faculty/HOD only)'
            ),
        ]
    )
    def list(self, request, *args, **kwargs):
        """List event registrations"""
        # Check if user can view registrations
        if request.user.role not in ['faculty', 'board_member']:
            raise PermissionDenied("Only faculty and board members can view registrations")
        
        return super().list(request, *args, **kwargs)


@extend_schema(tags=['Event Registration'])
class MyApplicationsView(generics.ListAPIView):
    """
    Get current student's event applications.
    
    GET /my-applications/ : List student's applications
    """
    
    serializer_class = MyApplicationsSerializer
    permission_classes = [IsStudent]
    queryset = EventRegistration.objects.none()
    filterset_fields = ['status']
    ordering = ['-applied_at']
    
    def get_queryset(self):
        """Get applications for current student"""
        if getattr(self, 'swagger_fake_view', False):
            return EventRegistration.objects.none()

        user = self.request.user
        if not getattr(user, 'is_authenticated', False):
            return EventRegistration.objects.none()

        return EventRegistration.objects.filter(
            student=user
        ).select_related('event').order_by('-applied_at')


# ============= EVENT DETAIL VIEW FOR STUDENTS =============

@extend_schema(tags=['Events'])
class EventDetailForStudentView(generics.RetrieveAPIView):
    """
    Get detailed event information with eligibility check for student.
    
    GET /events/{id}/details : Get event details
    """
    
    queryset = Event.objects.filter(is_active=True)
    serializer_class = EventDetailSerializer
    permission_classes = [IsStudent]
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve event with eligibility information"""
        event = self.get_object()
        serializer = self.get_serializer(event)
        
        # Check student eligibility
        is_eligible, message = EligibilityChecker.check_eligibility(request.user, event)
        
        data = serializer.data
        data['student_eligibility'] = {
            'is_eligible': is_eligible,
            'message': message
        }
        
        return Response(data)
