from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from accounts.models import User
import json


class Event(models.Model):
    """
    Event model for placement activities (drives, workshops, programs, internships)
    Supports both SQLite and PostgreSQL databases.
    """
    
    EVENT_TYPE_CHOICES = (
        ('drive', 'Placement Drive'),
        ('workshop', 'Workshop'),
        ('program', 'Training Program'),
        ('internship', 'Internship'),
    )
    
    # Basic Information
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=255)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES)
    description = models.CharField(max_length=500)  # Short summary
    detailed_description = models.TextField()  # Full explanation
    
    # Schedule
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    registration_deadline = models.DateTimeField()
    
    # Eligibility Criteria
    minimum_cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(10)]
    )
    # Using JSONField for SQLite compatibility (stores array as JSON)
    allowed_departments = models.JSONField(
        default=list,
        help_text="List of department codes/names eligible for this event"
    )
    allowed_batches = models.JSONField(
        default=list,
        help_text="List of batch years like ['2023-2027', '2022-2026']"
    )
    max_backlogs = models.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Maximum allowed active backlogs for students"
    )
    required_skills = models.TextField(
        blank=True,
        null=True,
        help_text="Comma-separated list of required skills"
    )
    
    # Rules and Regulations
    rules_and_regulations = models.TextField()
    
    # Capacity
    max_participants = models.IntegerField(validators=[MinValueValidator(1)])
    current_participants_count = models.IntegerField(default=0)
    
    # Status
    is_active = models.BooleanField(default=True)
    inactive_message = models.TextField(blank=True, null=True)
    
    # Messages Timeline (JSON field for announcements)
    # Structure: [{"timestamp": "ISO datetime", "message": "text"}, ...]
    messages = models.JSONField(default=list, blank=True)
    
    # Ownership
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_events',
        help_text="Board member who created event"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_datetime']
        indexes = [
            models.Index(fields=['is_active', '-start_datetime']),
            models.Index(fields=['created_by', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_event_type_display()})"
    
    def is_registration_open(self):
        """Check if registration is still open"""
        return self.is_active and timezone.now() <= self.registration_deadline
    
    def is_ongoing(self):
        """Check if event is currently happening"""
        now = timezone.now()
        return now >= self.start_datetime and now <= self.end_datetime
    
    def is_full(self):
        """Check if event has reached max capacity"""
        return self.current_participants_count >= self.max_participants
    
    def add_message(self, message_text):
        """Add a new timestamped message to the timeline"""
        if not isinstance(self.messages, list):
            self.messages = []
        
        self.messages.append({
            "timestamp": timezone.now().isoformat(),
            "message": message_text
        })
        self.save(update_fields=['messages'])
    
    def clean(self):
        """Validate event data"""
        if self.end_datetime <= self.start_datetime:
            raise ValidationError("End datetime must be after start datetime")
        if self.registration_deadline > self.start_datetime:
            raise ValidationError("Registration deadline must be before event start")
        if self.current_participants_count > self.max_participants:
            raise ValidationError("Current participants cannot exceed max participants")


class EventRegistration(models.Model):
    """
    Model for student registration/application to events
    """
    
    STATUS_CHOICES = (
        ('applied', 'Applied'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    )
    
    id = models.AutoField(primary_key=True)
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='registrations'
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='event_registrations'
    )
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='applied')
    
    # Eligibility check result
    eligibility_message = models.TextField(
        blank=True,
        null=True,
        help_text="Reason for rejection if ineligible"
    )
    
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('event', 'student')
        ordering = ['-applied_at']
        indexes = [
            models.Index(fields=['event', 'status']),
            models.Index(fields=['student', '-applied_at']),
        ]
    
    def __str__(self):
        return f"{self.student.mrce_email} - {self.event.title} ({self.status})"


class VisitorEventAccess(models.Model):
    """
    Model to track which visitors can view registrations for which events
    TPO/Principal can grant/revoke access to specific visitors
    """
    
    id = models.AutoField(primary_key=True)
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='visitor_access'
    )
    visitor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='event_access',
        limit_choices_to={'role': 'visitor'},
        help_text="Visitor user granted access"
    )
    
    granted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='granted_visitor_access',
        help_text="TPO/Principal who granted access"
    )
    
    granted_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('event', 'visitor')
        ordering = ['-granted_at']
        indexes = [
            models.Index(fields=['event', 'visitor']),
            models.Index(fields=['visitor', '-granted_at']),
        ]
    
    def __str__(self):
        return f"{self.visitor.mrce_email} -> {self.event.title}"
