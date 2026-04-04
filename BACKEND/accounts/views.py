from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import JSONParser, FormParser, MultiPartParser
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from .models import User, StudentProfile, FacultyProfile, Department, BoardMemberProfile, HODProfile, VisitorProfile
from .serializers import (
    FacultyRegistrationSerializer, BoardMemberRegistrationSerializer, VisitorRegistrationSerializer,
    StudentRegistrationSerializer, LoginSerializer, UserSerializer,
    StudentProfileSerializer, StudentProfileCreateSerializer, StudentProfileStudentUpdateSerializer, StudentPassoutUpdateSerializer,
    FacultyProfileSerializer, FacultyProfileCreateSerializer,
    BoardMemberProfileSerializer, BoardMemberProfileCreateSerializer,
    VisitorProfileSerializer, VisitorProfileCreateSerializer,
    DepartmentSerializer, DepartmentCreateSerializer,
    HODProfileSerializer, HODAssignmentSerializer,
)
from .permissions import (
    IsStudent,
    IsFaculty,
    IsBoardMember,
    IsSuperuser,
    IsVisitor,
    IsTPOOrPrincipal,
    get_user_department_name,
    department_filter_for_user,
)


# ============= CUSTOM PERMISSIONS =============


# ============= AUTHENTICATION APIs =============

@extend_schema(
    tags=['Authentication'],
    summary='List available departments for registration',
    description='Public endpoint that returns departments created by board leadership. Used to populate registration dropdowns.',
    responses={200: DepartmentSerializer(many=True)},
)
class PublicDepartmentListView(generics.ListAPIView):
    permission_classes = (AllowAny,)
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all().order_by('code')

@extend_schema(
    tags=['Authentication'],
    summary='Register Student with Complete Profile',
    description='Register a new student account with all academic and personal details. Email must be @mrce.in domain.',
    request=StudentRegistrationSerializer,
    responses={
        201: UserSerializer,
        400: OpenApiTypes.OBJECT,
    },
    examples=[
        OpenApiExample(
            'Student Registration Example',
            value={
                "mrce_email": "student123@mrce.in",
                "password": "SecurePass123!",
                "password2": "SecurePass123!",
                "full_name": "John Doe",
                "gender": "male",
                "date_of_birth": "2003-05-15",
                "phone_number": "9876543210",
                "personal_email": "john@gmail.com",
                "current_address": "Hostel Block A",
                "permanent_address": "123 Main St, City",
                "department": "Computer Science",
                "course_name": "B.Tech CSE",
                "cgpa": 8.5,
                "sgpa": 8.7,
                "intermediate_percentage": 92.5,
                "intermediate_board": "State Board",
                "intermediate_year": 2020,
                "tenth_percentage": 95.0,
                "tenth_board": "CBSE",
                "tenth_year": 2018,
                "attendance_percentage": 85.0,
                "backlogs_count": 0,
                "has_active_backlogs": False,
                "student_batch_start_year": 2021,
                "student_batch_end_year": 2025,
                "technical_skills": "Python, Django, React"
            },
            request_only=True,
        )
    ]
)
class StudentRegisterView(generics.CreateAPIView):
    """
    Student registration with complete profile data
    POST /api/auth/register-student/
    {
        "mrce_email": "student123@mrce.in",
        "password": "SecurePass123!",
        "password2": "SecurePass123!",
        
        "full_name": "John Doe",
        "gender": "male",
        "date_of_birth": "2003-05-15",
        "phone_number": "9876543210",
        "personal_email": "john@gmail.com",
        "current_address": "Hostel Block A, Room 101",
        "permanent_address": "123 Main St, City",
        
        "department": "Computer Science",
        "course_name": "B.Tech CSE",
        "cgpa": 8.5,
        "sgpa": 8.7,
        
        "intermediate_percentage": 92.5,
        "intermediate_board": "State Board",
        "intermediate_year": 2020,
        
        "tenth_percentage": 95.0,
        "tenth_board": "CBSE",
        "tenth_year": 2018,
        
        "attendance_percentage": 85.0,
        "backlogs_count": 0,
        "has_active_backlogs": false,
        
        "student_batch_start_year": 2021,
        "student_batch_end_year": 2025,
        
        "technical_skills": "Python, Django, React, JavaScript, SQL"
    }
    """
    permission_classes = (AllowAny,)
    serializer_class = StudentRegistrationSerializer
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Student registration successful. Your profile has been created. Please wait for faculty verification.',
        }, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['Authentication'],
    summary='Register Faculty with Profile',
    description='Register a new faculty account with profile details. Email must be @mrce.in domain.',
    request=FacultyRegistrationSerializer,
    responses={201: UserSerializer, 400: OpenApiTypes.OBJECT},
    examples=[
        OpenApiExample(
            'Faculty Registration Example',
            value={
                "mrce_email": "faculty@mrce.in",
                "password": "SecurePass123!",
                "password2": "SecurePass123!",
                "full_name": "Dr. John Smith",
                "faculty_id": "FAC001",
                "department": "Computer Science",
                "designation": "Assistant Professor",
                "phone_number": "9876543210",
                "personal_email": "john.smith@gmail.com"
            },
            request_only=True,
        )
    ]
)
class FacultyRegisterView(generics.CreateAPIView):
    """Faculty registration endpoint"""
    permission_classes = (AllowAny,)
    serializer_class = FacultyRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Faculty registration successful. Please wait for verification.',
        }, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['Authentication'],
    summary='Register Board Member with Profile',
    description='Register a new board member account. Email must be @mrce.in domain. Designation options: tpo, principal, coordinator, cell_member, hod, dean.',
    request=BoardMemberRegistrationSerializer,
    responses={201: UserSerializer, 400: OpenApiTypes.OBJECT},
    examples=[
        OpenApiExample(
            'Board Member Registration Example',
            value={
                "mrce_email": "tpo@mrce.in",
                "password": "SecurePass123!",
                "password2": "SecurePass123!",
                "full_name": "Mr. Jane Doe",
                "designation": "tpo",
                "phone_number": "9876543210",
                "personal_email": "jane.doe@gmail.com"
            },
            request_only=True,
        )
    ]
)
class BoardMemberRegisterView(generics.CreateAPIView):
    """
    Board Member registration with complete profile data
    POST /api/auth/register-board-member/
    {
        "mrce_email": "tpo@mrce.in",
        "password": "SecurePass123!",
        "password2": "SecurePass123!",
        "full_name": "Mr. Jane Doe",
        "designation": "tpo",
        "phone_number": "9876543210",
        "personal_email": "jane.doe@gmail.com"
    }
    
    Designation choices: tpo, principal, coordinator, cell_member, hod, dean
    """
    permission_classes = (AllowAny,)
    serializer_class = BoardMemberRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Board Member registration successful. Please wait for verification.',
        }, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['Authentication'],
    summary='Register Visitor with Profile',
    description='Register a new visitor account with profile details. Visitors can use company email domains.',
    request=VisitorRegistrationSerializer,
    responses={201: UserSerializer, 400: OpenApiTypes.OBJECT},
    examples=[
        OpenApiExample(
            'Visitor Registration Example',
            value={
                "mrce_email": "visitor@mrce.in",
                "password": "SecurePass123!",
                "password2": "SecurePass123!",
                "full_name": "Recruiter Name",
                "company_name": "ABC Corp",
                "designation": "Senior Visitor",
                "phone_number": "9876543210",
                "personal_email": "visitor@abccorp.com"
            },
            request_only=True,
        )
    ]
)
class VisitorRegisterView(generics.CreateAPIView):
    """Visitor registration endpoint"""
    permission_classes = (AllowAny,)
    serializer_class = VisitorRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response({
            'user': UserSerializer(user).data,
            'message': 'Visitor registration successful. Please wait for verification.',
        }, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['Authentication'],
    summary='User Login',
    description='Login with email and password. Accepts either mrce_email or email field. Returns JWT access and refresh tokens.',
    request=LoginSerializer,
    responses={
        200: OpenApiTypes.OBJECT,
        401: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
    },
    examples=[
        OpenApiExample(
            'Login Example',
            value={
                "mrce_email": "student123@mrce.in",
                "password": "SecurePass123!"
            },
            request_only=True,
        ),
        OpenApiExample(
            'Successful Login Response',
            value={
                "user": {
                    "id": 1,
                    "mrce_email": "student123@mrce.in",
                    "role": "student",
                    "is_verified": True,
                    "is_active": True
                },
                "message": "Login successful",
                "tokens": {
                    "refresh": "eyJ0eXAiOiJKV1QiLC...",
                    "access": "eyJ0eXAiOiJKV1QiLC..."
                }
            },
            response_only=True,
        )
    ]
)
class LoginView(APIView):
    """User login endpoint"""
    permission_classes = (AllowAny,)
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        mrce_email = serializer.validated_data['mrce_email']
        password = serializer.validated_data['password']

        # ModelBackend excludes inactive users in authenticate(), so check
        # credentials explicitly to provide a clearer activation error.
        user = User.objects.filter(mrce_email=mrce_email).first()
        if user is None or not user.check_password(password):
            return Response({
                'error': 'Invalid credentials'
            }, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active and not user.is_superuser:
            return Response({
                'error': 'Account not activated. Please wait for board member approval.'
            }, status=status.HTTP_403_FORBIDDEN)

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)

        return Response({
            'user': UserSerializer(user).data,
            'message': 'Login successful',
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Authentication'],
    summary='Get Current User Profile',
    description='Retrieve details of the currently authenticated user.',
    responses={200: UserSerializer},
)
class UserProfileView(generics.RetrieveAPIView):
    """Get current user details"""
    permission_classes = (IsAuthenticated,)
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


# ============= STUDENT APIs =============

@extend_schema(
    tags=['Student'],
    summary='Get or Update Student Profile',
    description='Retrieve or update the student profile. Profile is automatically created during registration.',
    responses={
        200: StudentProfileSerializer,
        404: OpenApiTypes.OBJECT,
    },
)
class StudentProfileView(generics.RetrieveUpdateAPIView):
    """Student profile management"""
    permission_classes = (IsAuthenticated, IsStudent)
    serializer_class = StudentProfileSerializer

    def get_object(self):
        try:
            return StudentProfile.objects.get(user=self.request.user)
        except StudentProfile.DoesNotExist:
            return Response({
                'error': 'Student profile not found. This should not happen - profile is created during registration.'
            }, status=status.HTTP_404_NOT_FOUND)
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()

        if instance.is_passed_out:
            return Response({
                'error': 'Passed out students cannot update profile fields.'
            }, status=status.HTTP_403_FORBIDDEN)

        serializer = StudentProfileStudentUpdateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        # Return with full serializer
        return Response(
            StudentProfileSerializer(instance).data,
            status=status.HTTP_200_OK
        )


# ============= FACULTY APIs =============

@extend_schema(
    tags=['Faculty'],
    summary='Get or Update Faculty Profile',
    description='Retrieve or update the faculty profile. Profile is auto-created if not exists.',
    responses={200: FacultyProfileSerializer},
)
class FacultyProfileView(generics.RetrieveUpdateAPIView):
    """Faculty profile management"""
    permission_classes = (IsAuthenticated, IsFaculty)
    serializer_class = FacultyProfileSerializer

    def get_object(self):
        profile, created = FacultyProfile.objects.get_or_create(user=self.request.user)
        return profile
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = FacultyProfileCreateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        return Response(
            FacultyProfileSerializer(instance).data,
            status=status.HTTP_200_OK
        )


@extend_schema(
    tags=['Faculty'],
    summary='Faculty Manage Students (GET/POST)',
    description='GET lists own-department students. POST verifies/unverifies/rejects a student from own department.',
    responses={200: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
)
@extend_schema_view(
    get=extend_schema(
        responses={200: StudentProfileSerializer(many=True)}
    ),
    post=extend_schema(
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
    ),
)
class FacultyStudentManagementView(APIView):
    """Single endpoint for faculty student listing and verification actions."""
    permission_classes = (IsAuthenticated, IsFaculty)

    def get(self, request):
        department_filter = department_filter_for_user(request.user)
        if department_filter is None:
            return Response([], status=status.HTTP_200_OK)
        students = StudentProfile.objects.select_related('user').filter(department_filter)
        return Response(StudentProfileSerializer(students, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        student_id = request.data.get('student_id')
        action = request.data.get('action')

        if not student_id:
            return Response({'error': 'student_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if action not in ('verify', 'unverify', 'reject'):
            return Response({'error': "action must be one of: verify, unverify, reject."}, status=status.HTTP_400_BAD_REQUEST)

        faculty_department = get_user_department_name(request.user)
        try:
            user = User.objects.get(id=student_id, role='student')
            student_profile = StudentProfile.objects.get(user=user)
        except (User.DoesNotExist, StudentProfile.DoesNotExist):
            return Response({'error': 'Student not found'}, status=status.HTTP_404_NOT_FOUND)

        if not faculty_department or student_profile.department.strip().lower() != faculty_department.strip().lower():
            return Response({'error': 'You can manage students only from your own department.'}, status=status.HTTP_403_FORBIDDEN)

        managed_user, error_response = _toggle_user_verification(student_id, 'student', action, 'Student')
        if error_response:
            return error_response

        if managed_user == 'deleted':
            return Response({'message': 'Student account rejected and deleted.'}, status=status.HTTP_200_OK)

        return Response({
            'message': f'Student {"verified" if action == "verify" else "unverified"} successfully',
            'user': UserSerializer(managed_user).data,
        }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Faculty'],
    summary='Faculty Student Action (Verify/Reject)',
    description='POST to verify, unverify, or reject a student by ID in URL path.',
    responses={200: UserSerializer, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
)
class FacultyStudentActionView(APIView):
    """Faculty action on specific student identified by URL path."""
    permission_classes = (IsAuthenticated, IsFaculty)

    def post(self, request, student_id, action):
        """Handle student action: verify, unverify, reject"""
        if action not in ('verify', 'unverify', 'reject'):
            return Response({'error': "action must be one of: verify, unverify, reject."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(id=student_id, role='student')
            student_profile = StudentProfile.objects.get(user=user)
        except (User.DoesNotExist, StudentProfile.DoesNotExist):
            return Response({'error': 'Student not found'}, status=status.HTTP_404_NOT_FOUND)

        faculty_department = get_user_department_name(request.user)
        if not faculty_department or student_profile.department.strip().lower() != faculty_department.strip().lower():
            return Response({'error': 'You can manage students only from your own department.'}, status=status.HTTP_403_FORBIDDEN)

        managed_user, error_response = _toggle_user_verification(student_id, 'student', action, 'Student')
        if error_response:
            return error_response

        if managed_user == 'deleted':
            return Response({'message': 'Student account rejected and deleted.'}, status=status.HTTP_200_OK)

        return Response({
            'message': f'Student {action}ed successfully',
            'user': UserSerializer(managed_user).data,
        }, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Student'],
    summary='Mark Student Passout Status',
    description='Faculty or HOD can mark passout status for students in their own department.',
    request=StudentPassoutUpdateSerializer,
    responses={200: UserSerializer, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
)
class MarkStudentPassoutView(APIView):
    """Faculty/HOD marks passout status for department students."""
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = StudentPassoutUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        student_id = serializer.validated_data['student_id']
        is_passed_out = serializer.validated_data['is_passed_out']

        try:
            user = User.objects.get(id=student_id, role='student')
            student_profile = StudentProfile.objects.get(user=user)
        except (User.DoesNotExist, StudentProfile.DoesNotExist):
            return Response({'error': 'Student not found'}, status=status.HTTP_404_NOT_FOUND)

        request_user = request.user
        allowed = False

        if request_user.role == 'faculty':
            faculty_department = get_user_department_name(request_user)
            allowed = bool(faculty_department) and student_profile.department.strip().lower() == faculty_department.strip().lower()

        elif request_user.role == 'board_member':
            board_profile = getattr(request_user, 'board_member_profile', None)
            if board_profile and board_profile.designation == 'hod' and board_profile.department is not None:
                student_department = student_profile.department.strip().lower()
                allowed = (
                    student_department == board_profile.department.name.strip().lower()
                    or student_department == board_profile.department.code.strip().lower()
                )

        if not allowed:
            return Response(
                {'error': 'Only faculty or HOD of the same department can mark passout status.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        student_profile.is_passed_out = is_passed_out
        student_profile.save(update_fields=['is_passed_out', 'updated_at'])

        return Response({
            'message': f'Student passout status updated to {is_passed_out}.',
            'student': StudentProfileSerializer(student_profile).data,
        }, status=status.HTTP_200_OK)


# ============= BOARD MEMBER APIs =============

@extend_schema(
    tags=['Board Member'],
    summary='Get or Update Board Member Profile',
    description='Retrieve or update the board member profile. Profile is auto-created if not exists.',
    responses={200: BoardMemberProfileSerializer},
)
class BoardMemberProfileView(generics.RetrieveUpdateAPIView):
    """Board member profile management"""
    permission_classes = (IsAuthenticated, IsBoardMember)
    serializer_class = BoardMemberProfileSerializer

    def get_object(self):
        profile, created = BoardMemberProfile.objects.get_or_create(user=self.request.user)
        return profile
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = BoardMemberProfileCreateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        return Response(
            BoardMemberProfileSerializer(instance).data,
            status=status.HTTP_200_OK
        )


@extend_schema(
    tags=['Board Member'],
    summary='Board Manage Students (GET/POST)',
    description='GET lists students based on designation scope. POST performs verify/reject or activate/deactivate.',
    responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
)
@extend_schema_view(
    get=extend_schema(
        responses={200: StudentProfileSerializer(many=True)}
    ),
    post=extend_schema(
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
    ),
)
class BoardMemberStudentManagementView(APIView):
    """Single endpoint for board student list and actions."""
    permission_classes = (IsAuthenticated, IsBoardMember)

    def get(self, request):
        base_queryset = StudentProfile.objects.select_related('user')
        profile = getattr(request.user, 'board_member_profile', None)
        if profile is None:
            return Response([], status=status.HTTP_200_OK)
        if profile.designation in ('tpo', 'principal'):
            queryset = base_queryset
        elif profile.designation == 'hod' and profile.department is not None:
            queryset = base_queryset.filter(
                Q(department__iexact=profile.department.name) |
                Q(department__iexact=profile.department.code)
            )
        else:
            queryset = StudentProfile.objects.none()
        return Response(StudentProfileSerializer(queryset, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        student_id = request.data.get('student_id')
        operation = request.data.get('operation')  # verify | activate
        if not student_id or operation not in ('verify', 'activate'):
            return Response({'error': 'student_id and operation (verify|activate) are required.'}, status=status.HTTP_400_BAD_REQUEST)

        bp = getattr(request.user, 'board_member_profile', None)
        if bp is None:
            return Response({'error': 'Board profile not found.'}, status=status.HTTP_403_FORBIDDEN)

        try:
            student_profile = StudentProfile.objects.select_related('user').get(user_id=student_id)
            target_user = student_profile.user
        except StudentProfile.DoesNotExist:
            return Response({'error': 'Student not found.'}, status=status.HTTP_404_NOT_FOUND)

        if bp.designation == 'hod':
            if bp.department is None:
                return Response({'error': 'HOD has no department assigned.'}, status=status.HTTP_403_FORBIDDEN)
            if student_profile.department.strip().lower() not in (bp.department.name.strip().lower(), bp.department.code.strip().lower()):
                return Response({'error': 'You can only manage students in your department.'}, status=status.HTTP_403_FORBIDDEN)

        if operation == 'verify':
            action = request.data.get('action')
            if action not in ('verify', 'unverify', 'reject'):
                return Response({'error': "action must be one of: verify, unverify, reject."}, status=status.HTTP_400_BAD_REQUEST)
            user, error_response = _toggle_user_verification(student_id, 'student', action, 'Student')
            if error_response:
                return error_response
            if user == 'deleted':
                return Response({'message': 'Student account rejected and deleted.'}, status=status.HTTP_200_OK)
            return Response({'message': f'Student {"verified" if action == "verify" else "unverified"} successfully', 'user': UserSerializer(user).data}, status=status.HTTP_200_OK)

        if bp.designation not in ('tpo', 'principal'):
            return Response({'error': 'Only TPO/Principal can activate student accounts.'}, status=status.HTTP_403_FORBIDDEN)

        active = request.data.get('active')
        if not isinstance(active, bool):
            return Response({'error': 'active must be true or false.'}, status=status.HTTP_400_BAD_REQUEST)
        if active and not target_user.is_verified:
            return Response({'error': 'Student must be verified before activation.'}, status=status.HTTP_400_BAD_REQUEST)
        target_user.is_active = active
        target_user.save(update_fields=['is_active', 'updated_at'])
        return Response({'message': f'Student {"activated" if active else "deactivated"} successfully', 'user': UserSerializer(target_user).data}, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Board Member'],
    summary='Board Member Student Action (Verify/Activate)',
    description='POST to verify, reject, or activate a student by ID in URL path.',
    responses={200: UserSerializer, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
)
class BoardMemberStudentActionView(APIView):
    """Board member action on specific student identified by URL path."""
    permission_classes = (IsAuthenticated, IsBoardMember)

    def post(self, request, student_id, action):
        """Handle student action: verify, unverify, reject, activate, deactivate"""
        if action not in ('verify', 'unverify', 'reject', 'activate', 'deactivate'):
            return Response({'error': "action must be one of: verify, unverify, reject, activate, deactivate."}, status=status.HTTP_400_BAD_REQUEST)

        bp = getattr(request.user, 'board_member_profile', None)
        if bp is None:
            return Response({'error': 'Board profile not found.'}, status=status.HTTP_403_FORBIDDEN)

        try:
            student_profile = StudentProfile.objects.select_related('user').get(user_id=student_id)
            target_user = student_profile.user
        except StudentProfile.DoesNotExist:
            return Response({'error': 'Student not found.'}, status=status.HTTP_404_NOT_FOUND)

        if bp.designation == 'hod':
            if bp.department is None:
                return Response({'error': 'HOD has no department assigned.'}, status=status.HTTP_403_FORBIDDEN)
            if student_profile.department.strip().lower() not in (bp.department.name.strip().lower(), bp.department.code.strip().lower()):
                return Response({'error': 'You can only manage students in your department.'}, status=status.HTTP_403_FORBIDDEN)

        # Handle verification actions
        if action in ('verify', 'unverify', 'reject'):
            user, error_response = _toggle_user_verification(student_id, 'student', action, 'Student')
            if error_response:
                return error_response
            if user == 'deleted':
                return Response({'message': 'Student account rejected and deleted.'}, status=status.HTTP_200_OK)
            return Response({'message': f'Student {action}ed successfully', 'user': UserSerializer(user).data}, status=status.HTTP_200_OK)

        # Handle activation actions
        if bp.designation not in ('tpo', 'principal'):
            return Response({'error': 'Only TPO/Principal can activate student accounts.'}, status=status.HTTP_403_FORBIDDEN)

        is_active = (action == 'activate')
        if is_active and not target_user.is_verified:
            return Response({'error': 'Student must be verified before activation.'}, status=status.HTTP_400_BAD_REQUEST)

        target_user.is_active = is_active
        target_user.save(update_fields=['is_active', 'updated_at'])
        return Response({'message': f'Student {action}d successfully', 'user': UserSerializer(target_user).data}, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Board Member'],
    summary='Board Manage Faculty (GET/POST)',
    description='GET lists faculty by scope. POST performs verify/reject or activate/deactivate.',
    responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
)
@extend_schema_view(
    get=extend_schema(
        responses={200: FacultyProfileSerializer(many=True)}
    ),
    post=extend_schema(
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
    ),
)
class BoardMemberFacultyManagementView(APIView):
    """Single endpoint for board faculty list and actions."""
    permission_classes = (IsAuthenticated, IsBoardMember)

    def get(self, request):
        profile = getattr(request.user, 'board_member_profile', None)
        if profile is None:
            return Response([], status=status.HTTP_200_OK)
        base_qs = FacultyProfile.objects.select_related('user')
        if profile.designation in ('tpo', 'principal'):
            queryset = base_qs
        elif profile.designation == 'hod' and profile.department is not None:
            queryset = base_qs.filter(
                Q(department__iexact=profile.department.name) |
                Q(department__iexact=profile.department.code)
            )
        else:
            queryset = FacultyProfile.objects.none()
        return Response(FacultyProfileSerializer(queryset, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        faculty_id = request.data.get('faculty_id')
        operation = request.data.get('operation')  # verify | activate
        if not faculty_id or operation not in ('verify', 'activate'):
            return Response({'error': 'faculty_id and operation (verify|activate) are required.'}, status=status.HTTP_400_BAD_REQUEST)

        bp = getattr(request.user, 'board_member_profile', None)
        if bp is None:
            return Response({'error': 'Board profile not found.'}, status=status.HTTP_403_FORBIDDEN)

        try:
            faculty_profile = FacultyProfile.objects.select_related('user').get(user_id=faculty_id)
            target_user = faculty_profile.user
        except FacultyProfile.DoesNotExist:
            return Response({'error': 'Faculty not found.'}, status=status.HTTP_404_NOT_FOUND)

        if bp.designation == 'hod':
            if bp.department is None:
                return Response({'error': 'HOD has no department assigned.'}, status=status.HTTP_403_FORBIDDEN)
            if faculty_profile.department.strip().lower() not in (bp.department.name.strip().lower(), bp.department.code.strip().lower()):
                return Response({'error': 'You can only manage faculty in your department.'}, status=status.HTTP_403_FORBIDDEN)

        if operation == 'verify':
            action = request.data.get('action')
            if action not in ('verify', 'unverify', 'reject'):
                return Response({'error': "action must be one of: verify, unverify, reject."}, status=status.HTTP_400_BAD_REQUEST)
            user, error_response = _toggle_user_verification(faculty_id, 'faculty', action, 'Faculty')
            if error_response:
                return error_response
            if user == 'deleted':
                return Response({'message': 'Faculty account rejected and deleted.'}, status=status.HTTP_200_OK)
            return Response({'message': f'Faculty {"verified" if action == "verify" else "unverified"} successfully', 'user': UserSerializer(user).data}, status=status.HTTP_200_OK)

        if bp.designation not in ('tpo', 'principal'):
            return Response({'error': 'Only TPO/Principal can activate faculty accounts.'}, status=status.HTTP_403_FORBIDDEN)

        active = request.data.get('active')
        if not isinstance(active, bool):
            return Response({'error': 'active must be true or false.'}, status=status.HTTP_400_BAD_REQUEST)
        target_user.is_active = active
        target_user.save(update_fields=['is_active', 'updated_at'])
        return Response({'message': f'Faculty {"activated" if active else "deactivated"} successfully', 'user': UserSerializer(target_user).data}, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Board Member'],
    summary='Board Manage Board Members (GET/POST)',
    description='TPO/Principal only. GET lists board members. POST verifies/rejects or activates/deactivates.',
    responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
)
@extend_schema_view(
    get=extend_schema(
        responses={200: BoardMemberProfileSerializer(many=True)}
    ),
    post=extend_schema(
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 403: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
    ),
)
class BoardMemberBoardMemberManagementView(APIView):
    """Single endpoint for board-member list and actions by TPO/Principal."""
    permission_classes = (IsAuthenticated, IsTPOOrPrincipal)

    def get(self, request):
        queryset = BoardMemberProfile.objects.select_related('user').exclude(user=request.user)
        return Response(BoardMemberProfileSerializer(queryset, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        target_id = request.data.get('board_member_id')
        operation = request.data.get('operation')  # verify | activate
        if not target_id or operation not in ('verify', 'activate'):
            return Response({'error': 'board_member_id and operation (verify|activate) are required.'}, status=status.HTTP_400_BAD_REQUEST)

        if int(target_id) == request.user.id:
            return Response({'error': 'You cannot manage your own board member account.'}, status=status.HTTP_403_FORBIDDEN)

        if operation == 'verify':
            action = request.data.get('action')
            if action not in ('verify', 'unverify', 'reject'):
                return Response({'error': "action must be one of: verify, unverify, reject."}, status=status.HTTP_400_BAD_REQUEST)
            user, error_response = _toggle_user_verification(target_id, 'board_member', action, 'Board member')
            if error_response:
                return error_response
            if user == 'deleted':
                return Response({'message': 'Board member account rejected and deleted.'}, status=status.HTTP_200_OK)
            return Response({'message': f'Board member {"verified" if action == "verify" else "unverified"} successfully', 'user': UserSerializer(user).data}, status=status.HTTP_200_OK)

        active = request.data.get('active')
        if not isinstance(active, bool):
            return Response({'error': 'active must be true or false.'}, status=status.HTTP_400_BAD_REQUEST)
        user, error_response = _toggle_user_activation(target_id, 'board_member', active, 'Board member')
        if error_response:
            return error_response
        return Response({'message': f'Board member {"activated" if active else "deactivated"} successfully', 'user': UserSerializer(user).data}, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Board Member'],
    summary='Board Manage Visitors (GET/POST)',
    description='TPO/Principal only. GET lists visitor users. POST verifies/rejects or activates/deactivates visitors.',
    responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
)
@extend_schema_view(
    get=extend_schema(
        responses={200: UserSerializer(many=True)}
    ),
    post=extend_schema(
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT}
    ),
)
class BoardMemberVisitorManagementView(APIView):
    """Single endpoint for visitor list and actions by TPO/Principal."""
    permission_classes = (IsAuthenticated, IsTPOOrPrincipal)

    def get(self, request):
        queryset = User.objects.filter(role='visitor').order_by('-created_at')
        return Response(UserSerializer(queryset, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        visitor_id = request.data.get('visitor_id')
        operation = request.data.get('operation')  # verify | activate
        if not visitor_id or operation not in ('verify', 'activate'):
            return Response({'error': 'visitor_id and operation (verify|activate) are required.'}, status=status.HTTP_400_BAD_REQUEST)

        if operation == 'verify':
            action = request.data.get('action')
            if action not in ('verify', 'unverify', 'reject'):
                return Response({'error': "action must be one of: verify, unverify, reject."}, status=status.HTTP_400_BAD_REQUEST)
            user, error_response = _toggle_user_verification(visitor_id, 'visitor', action, 'Visitor')
            if error_response:
                return error_response
            if user == 'deleted':
                return Response({'message': 'Visitor account rejected and deleted.'}, status=status.HTTP_200_OK)
            return Response({'message': f'Visitor {"verified" if action == "verify" else "unverified"} successfully', 'user': UserSerializer(user).data}, status=status.HTTP_200_OK)

        active = request.data.get('active')
        if not isinstance(active, bool):
            return Response({'error': 'active must be true or false.'}, status=status.HTTP_400_BAD_REQUEST)
        user, error_response = _toggle_user_activation(visitor_id, 'visitor', active, 'Visitor')
        if error_response:
            return error_response
        return Response({'message': f'Visitor {"activated" if active else "deactivated"} successfully', 'user': UserSerializer(user).data}, status=status.HTTP_200_OK)


@extend_schema(
    tags=['Board Member'],
    summary='Create or List Departments (Dept)',
    description='Only board members with TPO or Principal designation can create departments.',
    responses={200: DepartmentSerializer(many=True), 201: DepartmentSerializer},
)
class DepartmentListCreateView(generics.ListCreateAPIView):
    """Department list/create management for TPO and Principal."""
    permission_classes = (IsAuthenticated, IsTPOOrPrincipal)

    def get_queryset(self):
        return Department.objects.select_related('created_by').all().order_by('code')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return DepartmentCreateSerializer
        return DepartmentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        department = serializer.save(created_by=request.user)
        return Response(DepartmentSerializer(department).data, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['Board Member'],
    summary='Assign or Change Department HOD',
    description='Only TPO/Principal can assign or change the HOD for a department.',
    request=HODAssignmentSerializer,
    responses={200: HODProfileSerializer, 201: HODProfileSerializer},
)
class AssignDepartmentHODView(APIView):
    """Assign or replace HOD for a department."""
    permission_classes = (IsAuthenticated, IsTPOOrPrincipal)

    def post(self, request):
        serializer = HODAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        board_member_id = serializer.validated_data['board_member_id']
        department_id = serializer.validated_data['department_id']

        try:
            board_member = BoardMemberProfile.objects.get(id=board_member_id)
            department = Department.objects.get(id=department_id)
        except (BoardMemberProfile.DoesNotExist, Department.DoesNotExist):
            return Response({'error': 'Board member or department not found.'}, status=status.HTTP_404_NOT_FOUND)

        board_member.designation = 'hod'
        board_member.department = department
        board_member.save()

        hod_profile, created = HODProfile.objects.update_or_create(
            department=department,
            defaults={
                'board_member': board_member,
                'assigned_by': request.user,
            }
        )

        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(HODProfileSerializer(hod_profile).data, status=response_status)


# ============= VISITOR APIs =============

@extend_schema(
    tags=['Visitor'],
    summary='Get or Update Visitor Profile',
    description='Retrieve or update the visitor profile. Profile is auto-created if not exists.',
    responses={200: VisitorProfileSerializer},
)
class VisitorProfileView(generics.RetrieveUpdateAPIView):
    """Visitor profile management"""
    permission_classes = (IsAuthenticated, IsVisitor)
    serializer_class = VisitorProfileSerializer

    def get_object(self):
        profile, created = VisitorProfile.objects.get_or_create(
            user=self.request.user,
            defaults={
                'full_name': self.request.user.mrce_email,
                'company_name': 'Unknown Company',
                'designation': 'Visitor',
                'phone_number': '',
                'personal_email': self.request.user.mrce_email,
            }
        )
        return profile

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = VisitorProfileCreateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        return Response(
            VisitorProfileSerializer(instance).data,
            status=status.HTTP_200_OK
        )


@extend_schema(
    tags=['Visitor'],
    summary='List Active Students',
    description='Visitor users can view verified and active student profiles.',
    responses={200: StudentProfileSerializer(many=True)},
)
class VisitorStudentListView(generics.ListAPIView):
    """View students who applied for events."""
    permission_classes = (IsAuthenticated, IsVisitor)
    serializer_class = StudentProfileSerializer

    def get_queryset(self):
        """Get students from all event registrations."""
        if getattr(self, 'swagger_fake_view', False):
            return StudentProfile.objects.none()
        
        # Import here to avoid circular imports
        from activities.models import EventRegistration
        
        # Get students who registered for events
        registered_student_ids = EventRegistration.objects.filter(
            event__is_active=True
        ).values_list('student_id', flat=True).distinct()
        
        # Return their profiles (verified and active)
        return StudentProfile.objects.select_related('user').filter(
            user_id__in=registered_student_ids,
            user__is_verified=True,
            user__is_active=True
        )


def _toggle_user_verification(user_id, expected_role, action, role_label):
    """
    action: 'verify' | 'unverify' | 'reject'
    - verify   → set is_verified=True
    - unverify → set is_verified=False (keep account)
    - reject   → delete the account permanently
    """
    try:
        user = User.objects.get(id=user_id, role=expected_role)
    except User.DoesNotExist:
        return None, Response({'error': f'{role_label} not found'}, status=status.HTTP_404_NOT_FOUND)

    if action == 'reject':
        user.delete()
        return 'deleted', None

    user.is_verified = (action == 'verify')
    user.save(update_fields=['is_verified', 'updated_at'])
    return user, None


def _toggle_user_activation(user_id, expected_role, active, role_label):
    try:
        user = User.objects.get(id=user_id, role=expected_role)
    except User.DoesNotExist:
        return None, Response({'error': f'{role_label} not found'}, status=status.HTTP_404_NOT_FOUND)

    user.is_active = active
    user.save(update_fields=['is_active', 'updated_at'])
    return user, None


# ============= ADMIN APIs =============
# Note: Superusers can only be created using 'python manage.py createboardsuperuser'

@extend_schema(
    tags=['Admin'],
    summary='List All Users',
    description='List all users in the system. Only accessible by superusers.',
    responses={200: UserSerializer(many=True)},
)
class ManageUsersView(generics.ListAPIView):
    """List all users (superuser only)"""
    permission_classes = (IsAuthenticated, IsSuperuser)
    serializer_class = UserSerializer
    queryset = User.objects.all().order_by('-created_at')
