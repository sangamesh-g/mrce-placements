from django.urls import path
from .views import (
    # Authentication
    RegisterView, LoginView, UserProfileView,
    # Student
    StudentProfileView, StudentProfileCreateView,
    # Faculty
    FacultyProfileView, FacultyStudentListView, FacultyVerifyStudentView,
    # Board Member
    BoardMemberProfileView, BoardMemberStudentListView, BoardMemberActivateStudentView,
    # Superuser
    PromoteSuperuserView, ManageUsersView,
)

urlpatterns = [
    # ============= AUTHENTICATION APIs =============
    path('auth/register/', RegisterView.as_view(), name='auth_register'),
    path('auth/login/', LoginView.as_view(), name='auth_login'),
    path('auth/profile/', UserProfileView.as_view(), name='auth_profile'),
    
    # ============= STUDENT APIs =============
    path('student/profile/', StudentProfileView.as_view(), name='student_profile'),
    path('student/profile/create/', StudentProfileCreateView.as_view(), name='student_profile_create'),
    
    # ============= FACULTY APIs =============
    path('faculty/profile/', FacultyProfileView.as_view(), name='faculty_profile'),
    path('faculty/students/', FacultyStudentListView.as_view(), name='faculty_students'),
    path('faculty/verify-student/', FacultyVerifyStudentView.as_view(), name='faculty_verify_student'),
    
    # ============= BOARD MEMBER APIs =============
    path('board/profile/', BoardMemberProfileView.as_view(), name='board_profile'),
    path('board/students/', BoardMemberStudentListView.as_view(), name='board_students'),
    path('board/activate-student/', BoardMemberActivateStudentView.as_view(), name='board_activate_student'),
    
    # ============= SUPERUSER APIs =============
    path('admin/promote-superuser/', PromoteSuperuserView.as_view(), name='promote_superuser'),
    path('admin/users/', ManageUsersView.as_view(), name='manage_users'),
]
