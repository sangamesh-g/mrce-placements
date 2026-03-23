from django.urls import path
from .views import (
    # Authentication
    StudentRegisterView, FacultyRegisterView, BoardMemberRegisterView, VisitorRegisterView, LoginView, UserProfileView,
    PublicDepartmentListView,
    # Student
    StudentProfileView, MarkStudentPassoutView,
    # Faculty
    FacultyProfileView, FacultyStudentManagementView, FacultyStudentActionView,
    # Board Member
    BoardMemberStudentManagementView, BoardMemberFacultyManagementView, BoardMemberBoardMemberManagementView, BoardMemberVisitorManagementView,
    BoardMemberProfileView, BoardMemberStudentActionView,
    DepartmentListCreateView, AssignDepartmentHODView,
    # Visitor
    VisitorProfileView, VisitorStudentListView,
    # Admin
    ManageUsersView,
)

urlpatterns = [
    # ============= AUTHENTICATION APIs =============
    path('auth/register-student/', StudentRegisterView.as_view(), name='student_register'),
    path('auth/register-faculty/', FacultyRegisterView.as_view(), name='faculty_register'),
    path('auth/register-board-member/', BoardMemberRegisterView.as_view(), name='board_member_register'),
    path('auth/register-visitor/', VisitorRegisterView.as_view(), name='visitor_register'),
    path('auth/departments/', PublicDepartmentListView.as_view(), name='auth_departments'),
    path('auth/login/', LoginView.as_view(), name='auth_login'),
    path('auth/profile/', UserProfileView.as_view(), name='auth_profile'),
    
    # ============= STUDENT APIs =============
    path('student/profile/', StudentProfileView.as_view(), name='student_profile'),
    path('student/mark-passout/', MarkStudentPassoutView.as_view(), name='student_mark_passout'),
    
    # ============= FACULTY APIs =============
    path('faculty/profile/', FacultyProfileView.as_view(), name='faculty_profile'),
    path('faculty/manage-students/', FacultyStudentManagementView.as_view(), name='faculty_manage_students'),
    path('faculty/manage-students/<int:student_id>/<str:action>/', FacultyStudentActionView.as_view(), name='faculty_student_action'),
    
    # ============= BOARD MEMBER APIs =============
    path('board/profile/', BoardMemberProfileView.as_view(), name='board_profile'),
    path('board/manage-students/', BoardMemberStudentManagementView.as_view(), name='board_manage_students'),
    path('board/manage-students/<int:student_id>/<str:action>/', BoardMemberStudentActionView.as_view(), name='board_student_action'),
    path('board/manage-faculty/', BoardMemberFacultyManagementView.as_view(), name='board_manage_faculty'),
    path('board/manage-board-members/', BoardMemberBoardMemberManagementView.as_view(), name='board_manage_board_members'),
    path('board/manage-visitors/', BoardMemberVisitorManagementView.as_view(), name='board_manage_visitors'),
    path('board/departments/', DepartmentListCreateView.as_view(), name='board_departments'),
    path('board/assign-hod/', AssignDepartmentHODView.as_view(), name='board_assign_hod'),

    # ============= VISITOR APIs =============
    path('visitor/profile/', VisitorProfileView.as_view(), name='visitor_profile'),
    path('visitor/students/', VisitorStudentListView.as_view(), name='visitor_students'),
    
    # ============= ADMIN APIs =============
    # Note: Superusers can only be created using 'python manage.py createsuperuser'
    path('admin/users/', ManageUsersView.as_view(), name='manage_users'),
]
