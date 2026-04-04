from rest_framework import viewsets, generics, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from .models import Event, EventRegistration, VisitorEventAccess
from .serializers import (
    EventSerializer, EventCreateUpdateSerializer, EventListSerializer, EventDetailSerializer,
    AddMessageSerializer,
    EventRegistrationSerializer, RegisterForEventSerializer, MyApplicationsSerializer,
    RegistrationListSerializer, ToggleEventActiveSerializer,
    VisitorEventAccessSerializer, VisitorEventAccessCreateSerializer, VisitorAccessListSerializer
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


# ============= VISITOR EVENT ACCESS MANAGEMENT =============

@extend_schema(tags=['Visitor Access'])
class TPOVisitorAccessManagementView(generics.CreateAPIView, generics.DestroyAPIView):
    """
    TPO/Principal endpoint to grant/revoke visitor access to events.
    
    POST /api/visitor-access/grant/ : Grant access to visitor for event
    DELETE /api/visitor-access/{id}/ : Revoke access
    """
    
    permission_classes = [IsTPOOrPrincipal]
    serializer_class = VisitorEventAccessCreateSerializer
    
    def get_queryset(self):
        """Get visitor access records"""
        if getattr(self, 'swagger_fake_view', False):
            return VisitorEventAccess.objects.none()
        return VisitorEventAccess.objects.all()
    
    def create(self, request, *args, **kwargs):
        """Grant visitor access to event"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        visitor_id = serializer.validated_data['visitor_id']
        event_id = serializer.validated_data['event_id']
        
        from accounts.models import User
        visitor = get_object_or_404(User, id=visitor_id, role='visitor')
        event = get_object_or_404(Event, id=event_id)
        
        # Check if access already exists
        access = VisitorEventAccess.objects.filter(
            visitor=visitor,
            event=event
        ).first()
        
        if access:
            return Response(
                {'detail': 'Visitor already has access to this event'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create access record
        access = VisitorEventAccess.objects.create(
            event=event,
            visitor=visitor,
            granted_by=request.user
        )
        
        output_serializer = VisitorEventAccessSerializer(access)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(tags=['Visitor Access'])
class TPOVisitorAccessRevokeView(generics.DestroyAPIView):
    """
    TPO/Principal endpoint to revoke visitor access to events.
    
    DELETE /api/visitor-access/{id}/ : Revoke access
    """
    
    permission_classes = [IsTPOOrPrincipal]
    queryset = VisitorEventAccess.objects.all()
    serializer_class = VisitorEventAccessSerializer
    
    def destroy(self, request, *args, **kwargs):
        """Revoke visitor access to event"""
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(
            {'detail': 'Access revoked successfully'},
            status=status.HTTP_204_NO_CONTENT
        )


@extend_schema(tags=['Visitor Events'])
class VisitorAccessibleEventsView(generics.ListAPIView):
    """
    Get list of all active events accessible to visitors.
    
    GET /api/visitor/accessible-events/ : List accessible events
    """
    
    from accounts.permissions import IsVisitor
    permission_classes = [permissions.IsAuthenticated, IsVisitor]
    serializer_class = EventListSerializer
    
    def get_queryset(self):
        """Get all active events for visitors."""
        if getattr(self, 'swagger_fake_view', False):
            return Event.objects.none()

        return Event.objects.filter(is_active=True).order_by('-created_at')


@extend_schema(tags=['Visitor Events'])
class VisitorEventRegistrationsView(generics.ListAPIView):
    """
    Get list of students who applied for a specific event.
    
    GET /api/visitor/events/{event_id}/registrations/ : List event participants
    """
    
    from accounts.permissions import IsVisitor
    permission_classes = [permissions.IsAuthenticated, IsVisitor]
    serializer_class = RegistrationListSerializer
    
    def get_queryset(self):
        """Get registrations for a specific event for authenticated visitors."""
        if getattr(self, 'swagger_fake_view', False):
            return EventRegistration.objects.none()
        
        event_id = self.kwargs.get('event_id')
        event = get_object_or_404(Event, id=event_id)

        return EventRegistration.objects.filter(event=event)
    
    @extend_schema(
        parameters=[
            OpenApiParameter(
                'event_id',
                OpenApiTypes.INT,
                OpenApiParameter.PATH,
                description='Event ID'
            )
        ]
    )
    def list(self, request, *args, **kwargs):
        """List registrations for accessible event"""
        return super().list(request, *args, **kwargs)
