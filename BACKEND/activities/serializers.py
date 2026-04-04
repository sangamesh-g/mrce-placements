from rest_framework import serializers
from django.utils import timezone
from .models import Event, EventRegistration, VisitorEventAccess
from .permissions import EligibilityChecker
import json


class MessageSerializer(serializers.Serializer):
    """Serializer for message timeline items"""
    timestamp = serializers.DateTimeField()
    message = serializers.CharField()


class EventSerializer(serializers.ModelSerializer):
    """Complete serializer for Event model with all fields"""
    
    created_by_email = serializers.CharField(
        source='created_by.mrce_email',
        read_only=True
    )
    is_registration_open = serializers.SerializerMethodField()
    is_ongoing = serializers.SerializerMethodField()
    is_full = serializers.SerializerMethodField()
    available_spots = serializers.SerializerMethodField()
    messages = serializers.JSONField(required=False, default=list)
    
    class Meta:
        model = Event
        fields = [
            'id', 'title', 'event_type', 'description', 'detailed_description',
            'start_datetime', 'end_datetime', 'registration_deadline',
            'minimum_cgpa', 'allowed_departments', 'allowed_batches',
            'max_backlogs', 'required_skills',
            'rules_and_regulations',
            'max_participants', 'current_participants_count',
            'is_active', 'inactive_message',
            'messages',
            'created_by', 'created_by_email', 'created_at', 'updated_at',
            'is_registration_open', 'is_ongoing', 'is_full', 'available_spots'
        ]
        read_only_fields = [
            'id', 'created_by', 'created_by_email', 'created_at', 'updated_at',
            'current_participants_count'
        ]
    
    def get_is_registration_open(self, obj) -> bool:
        return obj.is_registration_open()
    
    def get_is_ongoing(self, obj) -> bool:
        return obj.is_ongoing()
    
    def get_is_full(self, obj) -> bool:
        return obj.is_full()
    
    def get_available_spots(self, obj) -> int:
        return max(0, obj.max_participants - obj.current_participants_count)
    
    def validate(self, data):
        """Validate event dates and constraints"""
        end_datetime = data.get('end_datetime') or self.instance.end_datetime if self.instance else None
        start_datetime = data.get('start_datetime') or self.instance.start_datetime if self.instance else None
        registration_deadline = data.get('registration_deadline') or self.instance.registration_deadline if self.instance else None
        
        if end_datetime and start_datetime and end_datetime <= start_datetime:
            raise serializers.ValidationError(
                "End datetime must be after start datetime"
            )
        
        if registration_deadline and start_datetime and registration_deadline > start_datetime:
            raise serializers.ValidationError(
                "Registration deadline must be before event start"
            )
        
        return data


class EventCreateUpdateSerializer(EventSerializer):
    """Serializer for creating and updating events (includes created_by)"""
    
    class Meta(EventSerializer.Meta):
        read_only_fields = [
            'id', 'created_by_email', 'created_at', 'updated_at',
            'current_participants_count'
        ]
    
    def create(self, validated_data):
        """Set the created_by user from request context"""
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)


class EventListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for event list endpoints"""
    
    created_by_email = serializers.CharField(
        source='created_by.mrce_email',
        read_only=True
    )
    available_spots = serializers.SerializerMethodField()
    
    class Meta:
        model = Event
        fields = [
            'id', 'title', 'event_type', 'description',
            'start_datetime', 'end_datetime', 'registration_deadline',
            'minimum_cgpa', 'allowed_departments',
            'max_participants', 'current_participants_count',
            'is_active',
            'created_by_email', 'created_at',
            'available_spots'
        ]
        read_only_fields = ['id', 'created_at', 'current_participants_count']
    
    def get_available_spots(self, obj) -> int:
        return max(0, obj.max_participants - obj.current_participants_count)


class EventDetailSerializer(EventSerializer):
    """Detailed serializer with all event information for detail view"""
    pass


class AddMessageSerializer(serializers.Serializer):
    """Serializer for adding messages to event timeline"""
    message = serializers.CharField(max_length=1000)
    
    def validate_message(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Message cannot be empty")
        return value.strip()


class EventRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for EventRegistration model"""
    
    student_email = serializers.CharField(
        source='student.mrce_email',
        read_only=True
    )
    event_title = serializers.CharField(
        source='event.title',
        read_only=True
    )
    event_type = serializers.CharField(
        source='event.event_type',
        read_only=True
    )
    
    class Meta:
        model = EventRegistration
        fields = [
            'id', 'event', 'student', 'student_email',
            'event_title', 'event_type',
            'status', 'eligibility_message',
            'applied_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'student', 'student_email',
            'event_title', 'event_type',
            'eligibility_message', 'applied_at', 'updated_at'
        ]


class RegisterForEventSerializer(serializers.Serializer):
    """Serializer for registering a student for an event"""
    event_id = serializers.IntegerField()
    
    def validate_event_id(self, value):
        try:
            Event.objects.get(id=value)
        except Event.DoesNotExist:
            raise serializers.ValidationError("Event not found")
        return value
    
    def create(self, validated_data):
        """Create event registration with eligibility check"""
        event = Event.objects.get(id=validated_data['event_id'])
        student = self.context['request'].user
        
        # Check if event is active
        if not event.is_active:
            raise serializers.ValidationError("This event is not active")
        
        # Check registration deadline
        if not event.is_registration_open():
            raise serializers.ValidationError("Registration deadline for this event has passed")
        
        # Check if event is full
        if event.is_full():
            raise serializers.ValidationError("Event has reached maximum capacity")
        
        # Check eligibility
        is_eligible, message = EligibilityChecker.check_eligibility(student, event)
        
        # Check for duplicate registration
        existing = EventRegistration.objects.filter(
            event=event, 
            student=student
        ).first()
        
        if existing:
            raise serializers.ValidationError("You have already applied for this event")
        
        # Create registration
        status = 'approved' if is_eligible else 'applied'
        registration = EventRegistration.objects.create(
            event=event,
            student=student,
            status=status,
            eligibility_message=message if not is_eligible else None
        )
        
        # Update current participants if approved
        if status == 'approved' and not event.is_full():
            event.current_participants_count += 1
            event.save(update_fields=['current_participants_count'])
        
        return registration


class MyApplicationsSerializer(serializers.ModelSerializer):
    """Serializer for student's event applications"""
    
    event_title = serializers.CharField(
        source='event.title',
        read_only=True
    )
    event_type = serializers.CharField(
        source='event.event_type',
        read_only=True
    )
    start_datetime = serializers.DateTimeField(
        source='event.start_datetime',
        read_only=True
    )
    end_datetime = serializers.DateTimeField(
        source='event.end_datetime',
        read_only=True
    )
    registration_deadline = serializers.DateTimeField(
        source='event.registration_deadline',
        read_only=True
    )
    
    class Meta:
        model = EventRegistration
        fields = [
            'id', 'event', 'event_title', 'event_type',
            'status', 'eligibility_message',
            'start_datetime', 'end_datetime', 'registration_deadline',
            'applied_at', 'updated_at'
        ]
        read_only_fields = fields


class RegistrationListSerializer(serializers.ModelSerializer):
    """Serializer for listing event registrations (for faculty/HOD viewing)"""
    
    student_email = serializers.CharField(
        source='student.mrce_email',
        read_only=True
    )
    student_name = serializers.SerializerMethodField()
    student_department = serializers.SerializerMethodField()
    student_batch = serializers.SerializerMethodField()
    
    class Meta:
        model = EventRegistration
        fields = [
            'id', 'student', 'student_email', 'student_name',
            'student_department', 'student_batch',
            'status', 'eligibility_message',
            'applied_at', 'updated_at'
        ]
        read_only_fields = fields
    
    def get_student_name(self, obj) -> str:
        try:
            return obj.student.student_profile.full_name
        except:
            return "N/A"
    
    def get_student_department(self, obj) -> str:
        try:
            return obj.student.student_profile.department
        except:
            return "N/A"
    
    def get_student_batch(self, obj) -> str:
        try:
            profile = obj.student.student_profile
            return f"{profile.student_batch_start_year}-{profile.student_batch_end_year}"
        except:
            return "N/A"


class ToggleEventActiveSerializer(serializers.Serializer):
    """Serializer for toggling event active/inactive status"""
    is_active = serializers.BooleanField()
    inactive_message = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )
    
    def validate(self, data):
        """Require message when deactivating"""
        if not data.get('is_active') and not data.get('inactive_message'):
            raise serializers.ValidationError(
                "inactive_message is required when deactivating an event"
            )
        return data


class VisitorEventAccessSerializer(serializers.ModelSerializer):
    """Serializer for VisitorEventAccess model"""
    
    visitor_email = serializers.CharField(
        source='visitor.mrce_email',
        read_only=True
    )
    event_title = serializers.CharField(
        source='event.title',
        read_only=True
    )
    granted_by_email = serializers.CharField(
        source='granted_by.mrce_email',
        read_only=True
    )
    
    class Meta:
        model = VisitorEventAccess
        fields = [
            'id', 'event', 'event_title', 'visitor', 'visitor_email',
            'granted_by', 'granted_by_email', 'granted_at'
        ]
        read_only_fields = [
            'id', 'granted_by', 'granted_by_email', 'granted_at'
        ]


class VisitorEventAccessCreateSerializer(serializers.Serializer):
    """Serializer for granting/revoking visitor access to event"""
    
    visitor_id = serializers.IntegerField()
    event_id = serializers.IntegerField()
    
    def validate_visitor_id(self, value):
        try:
            from accounts.models import User
            visitor = User.objects.get(id=value, role='visitor')
        except User.DoesNotExist:
            raise serializers.ValidationError("Visitor not found")
        return value
    
    def validate_event_id(self, value):
        try:
            Event.objects.get(id=value)
        except Event.DoesNotExist:
            raise serializers.ValidationError("Event not found")
        return value


class VisitorAccessListSerializer(serializers.ModelSerializer):
    """Serializer for listing events visitors have access to (for visitors)"""
    
    event_title = serializers.CharField(
        source='event.title',
        read_only=True
    )
    event_type = serializers.CharField(
        source='event.event_type',
        read_only=True
    )
    event_start = serializers.DateTimeField(
        source='event.start_datetime',
        read_only=True
    )
    event_end = serializers.DateTimeField(
        source='event.end_datetime',
        read_only=True
    )
    event_description = serializers.CharField(
        source='event.description',
        read_only=True
    )
    
    class Meta:
        model = VisitorEventAccess
        fields = [
            'id', 'event', 'event_title', 'event_type',
            'event_start', 'event_end', 'event_description', 'granted_at'
        ]
        read_only_fields = fields
