from django.db.models import Q
from rest_framework import permissions


def get_user_department(user):
    """Return Department object for HOD users, otherwise None."""
    if not getattr(user, 'is_authenticated', False):
        return None

    if getattr(user, 'role', None) != 'board_member':
        return None

    try:
        profile = user.board_member_profile
    except Exception:
        return None

    if profile.designation != 'hod':
        return None

    return profile.department


def get_user_department_name(user):
    """Return faculty department text if available."""
    if not getattr(user, 'is_authenticated', False):
        return None

    if getattr(user, 'role', None) != 'faculty':
        return None

    try:
        return (user.faculty_profile.department or '').strip()
    except Exception:
        return None


def department_filter_for_user(user):
    """Build a student-profile department filter for HOD or faculty users."""
    hod_department = get_user_department(user)
    if hod_department is not None:
        return Q(department__iexact=hod_department.name) | Q(department__iexact=hod_department.code)

    faculty_department = get_user_department_name(user)
    if faculty_department:
        return Q(department__iexact=faculty_department)

    return None


class IsStudent(permissions.BasePermission):
    """Permission for student role."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'student'


class IsFaculty(permissions.BasePermission):
    """Permission for faculty role."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'faculty'


class IsBoardMember(permissions.BasePermission):
    """Permission for board member role."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'board_member'


class IsSuperuser(permissions.BasePermission):
    """Permission for superuser."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_superuser


class IsVisitor(permissions.BasePermission):
    """Permission for visitor role."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'visitor'


class IsTPOOrPrincipal(permissions.BasePermission):
    """Allow only board members with TPO/Principal designation."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated or request.user.role != 'board_member':
            return False

        try:
            profile = request.user.board_member_profile
        except Exception:
            return False

        return profile.designation in ('tpo', 'principal')


class CanManageDepartmentData(permissions.BasePermission):
    """TPO/Principal can manage all data; HOD can manage their own department data."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        if request.user.role != 'board_member':
            return False

        try:
            profile = request.user.board_member_profile
        except Exception:
            return False

        if profile.designation in ('tpo', 'principal'):
            return True

        return profile.designation == 'hod' and profile.department is not None


class CanViewDepartmentData(permissions.BasePermission):
    """TPO/Principal can view all; HOD/Faculty can view only their department data."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        if request.user.role == 'board_member':
            try:
                profile = request.user.board_member_profile
            except Exception:
                return False

            if profile.designation in ('tpo', 'principal'):
                return True

            return profile.designation == 'hod' and profile.department is not None

        if request.user.role == 'faculty':
            return bool(get_user_department_name(request.user))

        return False
