from django.urls import path
from .views import (
    # Authentication
    StudentRegisterView, FacultyRegisterView, BoardMemberRegisterView, VisitorRegisterView, LoginView, UserProfileView,
    # Student
    StudentProfileView, MarkStudentPassoutView,
    # Faculty
    FacultyProfileView, FacultyStudentListView, FacultyVerifyStudentView,
    # Board Member
    BoardMemberProfileView, BoardMemberStudentListView, BoardMemberFacultyListView, BoardMemberBoardMemberListView,
    BoardMemberVerifyStudentView, BoardMemberVerifyFacultyView, BoardMemberVerifyVisitorView, BoardMemberVerifyBoardMemberView,
    BoardMemberActivateStudentView, BoardMemberActivateFacultyView, BoardMemberActivateVisitorView, BoardMemberActivateBoardMemberView,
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
    path('auth/login/', LoginView.as_view(), name='auth_login'),
    path('auth/profile/', UserProfileView.as_view(), name='auth_profile'),
    
    # ============= STUDENT APIs =============
    path('student/profile/', StudentProfileView.as_view(), name='student_profile'),
    path('student/mark-passout/', MarkStudentPassoutView.as_view(), name='student_mark_passout'),
    
    # ============= FACULTY APIs =============
    path('faculty/profile/', FacultyProfileView.as_view(), name='faculty_profile'),
    path('faculty/students/', FacultyStudentListView.as_view(), name='faculty_students'),
        path('faculty/verify-student/', FacultyVerifyStudentView.as_view(), name='faculty_verify_student'),
    
    # ============= BOARD MEMBER APIs =============
    path('board/profile/', BoardMemberProfileView.as_view(), name='board_profile'),
    path('board/students/', BoardMemberStudentListView.as_view(), name='board_students'),
        path('board/faculty/', BoardMemberFacultyListView.as_view(), name='board_faculty'),
        path('board/board-members/', BoardMemberBoardMemberListView.as_view(), name='board_board_members'),
    path('board/verify-student/', BoardMemberVerifyStudentView.as_view(), name='board_verify_student'),
    path('board/verify-faculty/', BoardMemberVerifyFacultyView.as_view(), name='board_verify_faculty'),
    path('board/verify-visitor/', BoardMemberVerifyVisitorView.as_view(), name='board_verify_visitor'),
    path('board/verify-board-member/', BoardMemberVerifyBoardMemberView.as_view(), name='board_verify_board_member'),
    path('board/activate-student/', BoardMemberActivateStudentView.as_view(), name='board_activate_student'),
    path('board/activate-faculty/', BoardMemberActivateFacultyView.as_view(), name='board_activate_faculty'),
    path('board/activate-visitor/', BoardMemberActivateVisitorView.as_view(), name='board_activate_visitor'),
    path('board/activate-board-member/', BoardMemberActivateBoardMemberView.as_view(), name='board_activate_board_member'),
    path('board/departments/', DepartmentListCreateView.as_view(), name='board_departments'),
    path('board/assign-hod/', AssignDepartmentHODView.as_view(), name='board_assign_hod'),

    # ============= VISITOR APIs =============
    path('visitor/profile/', VisitorProfileView.as_view(), name='visitor_profile'),
    path('visitor/students/', VisitorStudentListView.as_view(), name='visitor_students'),
    
    # ============= ADMIN APIs =============
    # Note: Superusers can only be created using 'python manage.py createsuperuser'
    path('admin/users/', ManageUsersView.as_view(), name='manage_users'),
]
