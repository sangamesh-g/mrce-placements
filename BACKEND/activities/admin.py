from django.contrib import admin
from django.utils.html import format_html
from .models import Event, EventRegistration


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """Admin panel for Event model"""
    
    list_display = [
        'title', 'event_type', 'start_datetime', 'registration_deadline',
        'participant_count', 'is_active_display', 'created_by'
    ]
    list_filter = ['event_type', 'is_active', 'created_at', 'start_datetime']
    search_fields = ['title', 'description', 'created_by__mrce_email']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'event_type', 'description', 'detailed_description')
        }),
        ('Schedule', {
            'fields': ('start_datetime', 'end_datetime', 'registration_deadline')
        }),
        ('Eligibility Criteria', {
            'fields': (
                'minimum_cgpa', 'allowed_departments', 'allowed_batches',
                'max_backlogs', 'required_skills'
            ),
            'description': 'Define eligibility requirements for students'
        }),
        ('Capacity & Participation', {
            'fields': ('max_participants', 'current_participants_count')
        }),
        ('Status', {
            'fields': ('is_active', 'inactive_message')
        }),
        ('Messages & Timeline', {
            'fields': ('messages',),
            'description': 'JSON array of timestamped messages'
        }),
        ('Governance', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'description': 'Event ownership and audit trail'
        }),
        ('Rules & Regulations', {
            'fields': ('rules_and_regulations',),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'created_by']
    
    def participant_count(self, obj):
        """Display participant count with tooltip"""
        capacity = f"{obj.current_participants_count}/{obj.max_participants}"
        if obj.is_full():
            return format_html(
                '<span style="color: red; font-weight: bold;">{}</span>',
                capacity
            )
        return capacity
    participant_count.short_description = 'Participants'
    
    def is_active_display(self, obj):
        """Display active status with color"""
        if obj.is_active:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Active</span>'
            )
        return format_html(
            '<span style="color: red;">✗ Inactive</span>'
        )
    is_active_display.short_description = 'Status'
    
    def get_readonly_fields(self, request, obj=None):
        """Make created_by read-only for existing objects"""
        if obj:
            return self.readonly_fields + ['created_by']
        return self.readonly_fields


@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    """Admin panel for EventRegistration model"""
    
    list_display = [
        'student_email', 'event_title', 'status_badge', 'applied_at', 'updated_at'
    ]
    list_filter = ['status', 'applied_at', 'event__event_type']
    search_fields = ['student__mrce_email', 'event__title']
    readonly_fields = ['applied_at', 'updated_at', 'student', 'event']
    
    fieldsets = (
        ('Registration Details', {
            'fields': ('event', 'student'),
            'description': 'Shows the event and student who applied'
        }),
        ('Status', {
            'fields': ('status', 'eligibility_message')
        }),
        ('Timeline', {
            'fields': ('applied_at', 'updated_at')
        }),
    )
    
    def student_email(self, obj):
        """Display student email"""
        return obj.student.mrce_email
    student_email.short_description = 'Student'
    
    def event_title(self, obj):
        """Display event title"""
        return obj.event.title
    event_title.short_description = 'Event'
    
    def status_badge(self, obj):
        """Display status as colored badge"""
        colors = {
            'applied': '#FFA500',      # Orange
            'approved': '#008000',     # Green
            'rejected': '#FF0000',     # Red
            'cancelled': '#808080',    # Gray
        }
        color = colors.get(obj.status, '#000000')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'



