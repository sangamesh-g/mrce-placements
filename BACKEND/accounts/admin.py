from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, StudentProfile, FacultyProfile, Department, BoardMemberProfile, HODProfile, VisitorProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin interface for custom User model"""
    
    list_display = ('mrce_email', 'role', 'is_verified', 'is_active', 'is_superuser', 'created_at')
    list_filter = ('role', 'is_verified', 'is_active', 'is_superuser', 'placement_student_member', 'placement_faculty_member')
    search_fields = ('mrce_email',)
    ordering = ('-created_at',)
    
    fieldsets = (
        (None, {'fields': ('mrce_email', 'password')}),
        ('Role & Permissions', {'fields': ('role', 'is_verified', 'is_active', 'is_superuser')}),
        ('Placement Participation', {'fields': ('placement_student_member', 'placement_faculty_member')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('mrce_email', 'password1', 'password2', 'role'),
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    """Admin interface for Student Profile"""
    
    list_display = ('full_name', 'user', 'department', 'cgpa', 'has_active_backlogs', 'is_passed_out', 'created_at')
    list_filter = ('department', 'has_active_backlogs', 'is_passed_out', 'gender')
    search_fields = ('full_name', 'user__mrce_email', 'department')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('User', {'fields': ('user',)}),
        ('Personal Information', {
            'fields': ('full_name', 'gender', 'date_of_birth', 'phone_number', 'personal_email')
        }),
        ('Address', {
            'fields': ('current_address', 'permanent_address')
        }),
        ('Academic Information', {
            'fields': ('department', 'course_name', 'course_percentage', 'cgpa', 'sgpa',
                      'intermediate_percentage', 'intermediate_board', 'intermediate_year',
                      'tenth_percentage', 'tenth_board', 'tenth_year',
                      'attendance_percentage', 'backlogs_count', 'has_active_backlogs',
                      'student_batch_start_year', 'student_batch_end_year')
        }),
        ('Professional Information', {
            'fields': ('technical_skills', 'internship_company', 'internship_duration',
                      'internship_description', 'work_experience_company', 'work_experience_role',
                      'work_experience_duration', 'certifications')
        }),
        ('Documents', {
            'fields': ('resume_file', 'certificates_files', 'marksheets_files', 'other_documents')
        }),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(FacultyProfile)
class FacultyProfileAdmin(admin.ModelAdmin):
    """Admin interface for Faculty Profile"""
    
    list_display = ('full_name', 'faculty_id', 'designation', 'department', 'user')
    list_filter = ('department', 'designation')
    search_fields = ('full_name', 'faculty_id', 'user__mrce_email')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(BoardMemberProfile)
class BoardMemberProfileAdmin(admin.ModelAdmin):
    """Admin interface for Board Member Profile"""
    
    list_display = ('full_name', 'designation', 'department', 'user')
    list_filter = ('designation', 'department')
    search_fields = ('full_name', 'user__mrce_email')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    """Admin interface for Department."""

    list_display = ('code', 'name', 'created_by', 'created_at')
    search_fields = ('code', 'name', 'created_by__mrce_email')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(HODProfile)
class HODProfileAdmin(admin.ModelAdmin):
    """Admin interface for HOD Profile."""

    list_display = ('board_member', 'department', 'assigned_by', 'assigned_at')
    search_fields = ('board_member__full_name', 'department__code', 'department__name', 'assigned_by__mrce_email')
    readonly_fields = ('assigned_at', 'updated_at')


@admin.register(VisitorProfile)
class VisitorProfileAdmin(admin.ModelAdmin):
    """Admin interface for Visitor Profile"""

    list_display = ('full_name', 'company_name', 'designation', 'user')
    list_filter = ('company_name', 'designation')
    search_fields = ('full_name', 'company_name', 'user__mrce_email')
    readonly_fields = ('created_at', 'updated_at')
