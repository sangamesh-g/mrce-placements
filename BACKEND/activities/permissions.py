
from rest_framework import permissions
from django.db.models import Q


class IsBoardMember(permissions.BasePermission):
    """Allow only board members (TPO, Principal, HOD, Dean, Placement Coordinator)"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == 'board_member'
        )


class IsStudent(permissions.BasePermission):
    """Allow only students"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == 'student'
        )


class IsFacultyOrHOD(permissions.BasePermission):
    """Allow faculty or HOD users"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role in ['faculty', 'board_member']
        )


class CanManageEvent(permissions.BasePermission):
    """
    Allow board members to create, update, and toggle event status.
    Read permission for all authenticated users.
    """
    
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            # GET requests: allow all authenticated users
            return request.user and request.user.is_authenticated
        else:
            # POST, PUT, PATCH: only board members
            return (
                request.user and 
                request.user.is_authenticated and 
                request.user.role == 'board_member'
            )
    
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Only event creator can update their own event
        return obj.created_by == request.user


class CanRegisterForEvent(permissions.BasePermission):
    """Allow only students to register for events"""
    
    def has_permission(self, request, view):
        return (
            request.user and 
            request.user.is_authenticated and 
            request.user.role == 'student'
        )


def get_user_department(user):
    """
    Get the department of HOD or faculty user.
    Returns department name for HOD, department text for faculty.
    """
    if not user or not user.is_authenticated:
        return None
    
    # For HOD (board member with HOD designation)
    if user.role == 'board_member':
        try:
            profile = user.board_member_profile
            if profile.designation == 'hod':
                return profile.department
        except:
            pass
    
    # For Faculty
    if user.role == 'faculty':
        try:
            return user.faculty_profile.department
        except:
            pass
    
    return None


def get_student_department(student_user):
    """Get the department of a student user"""
    try:
        return student_user.student_profile.department
    except:
        return None


def get_student_backlogs(student_user):
    """Get the active backlogs count for a student"""
    try:
        return student_user.student_profile.backlogs_count
    except:
        return 0


def get_student_cgpa(student_user):
    """Get the CGPA of a student"""
    try:
        return float(student_user.student_profile.cgpa)
    except:
        return 0.0


def get_student_batch(student_user):
    """Get the batch years of a student as 'YYYY-YYYY' format"""
    try:
        profile = student_user.student_profile
        return f"{profile.student_batch_start_year}-{profile.student_batch_end_year}"
    except:
        return None


class EligibilityChecker:
    """Helper class to check event eligibility for students"""
    
    @staticmethod
    def check_eligibility(student, event):
        """
        Check if student is eligible for the event.
        Returns: (is_eligible: bool, message: str)
        """
        # Check CGPA
        student_cgpa = get_student_cgpa(student)
        if student_cgpa < float(event.minimum_cgpa):
            return False, f"CGPA {student_cgpa} is below minimum required {event.minimum_cgpa}"
        
        # Check Department
        student_dept = get_student_department(student)
        if student_dept and event.allowed_departments:
            # Check if student department matches any allowed department
            is_dept_eligible = any(
                student_dept.lower() == allowed.lower() 
                for allowed in event.allowed_departments
            )
            if not is_dept_eligible:
                return False, f"Department {student_dept} is not eligible for this event"
        
        # Check Batch
        student_batch = get_student_batch(student)
        if student_batch and event.allowed_batches:
            if student_batch not in event.allowed_batches:
                return False, f"Batch {student_batch} is not eligible for this event"
        
        # Check Backlogs
        student_backlogs = get_student_backlogs(student)
        if student_backlogs > event.max_backlogs:
            return False, f"Active backlogs ({student_backlogs}) exceed maximum allowed ({event.max_backlogs})"
        
        return True, "Eligible"
