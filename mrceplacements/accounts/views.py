from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import User, StudentProfile, FacultyProfile, BoardMemberProfile
from .serializers import (
    FacultyRegistrationSerializer, BoardMemberRegistrationSerializer,
    StudentRegistrationSerializer, LoginSerializer, UserSerializer,
    StudentProfileSerializer, StudentProfileCreateSerializer,
    FacultyProfileSerializer, FacultyProfileCreateSerializer,
    BoardMemberProfileSerializer, BoardMemberProfileCreateSerializer,
    StudentVerificationSerializer, StudentActivationSerializer
)


# ============= CUSTOM PERMISSIONS =============

class IsStudent(permissions.BasePermission):
    """Permission for student role"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'student'


class IsFaculty(permissions.BasePermission):
    """Permission for faculty role"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'faculty'


class IsBoardMember(permissions.BasePermission):
    """Permission for board member role"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'board_member'


class IsSuperuser(permissions.BasePermission):
    """Permission for superuser"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_superuser


# ============= AUTHENTICATION APIs =============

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

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Student registration successful. Your profile has been created. Please wait for faculty verification.',
        }, status=status.HTTP_201_CREATED)


class FacultyRegisterView(generics.CreateAPIView):
    """
    Faculty registration with complete profile data
    POST /api/auth/register-faculty/
    {
        "mrce_email": "faculty@mrce.in",
        "password": "SecurePass123!",
        "password2": "SecurePass123!",
        "full_name": "Dr. John Smith",
        "faculty_id": "FAC001",
        "department": "Computer Science",
        "designation": "Assistant Professor",
        "phone_number": "9876543210",
        "personal_email": "john.smith@gmail.com"
    }
    """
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


class LoginView(APIView):
    """
    User login with MRCE email
    POST /api/auth/login/
    {
        "mrce_email": "student123@mrce.in",
        "password": "SecurePass123!"
    }
    """
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        mrce_email = serializer.validated_data['mrce_email'].lower()
        password = serializer.validated_data['password']
        
        user = authenticate(request, username=mrce_email, password=password)
        
        if user is not None:
            # Check if user is active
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
        else:
            return Response({
                'error': 'Invalid credentials'
            }, status=status.HTTP_401_UNAUTHORIZED)


class UserProfileView(generics.RetrieveAPIView):
    """
    Get current user details
    GET /api/auth/profile/
    """
    permission_classes = (IsAuthenticated,)
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


# ============= STUDENT APIs =============

class StudentProfileView(generics.RetrieveUpdateAPIView):
    """
    Get or update student profile
    GET/PUT /api/student/profile/
    Note: Profile is automatically created during student registration
    """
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
        serializer = StudentProfileCreateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        # Return with full serializer
        return Response(
            StudentProfileSerializer(instance).data,
            status=status.HTTP_200_OK
        )


# ============= FACULTY APIs =============

class FacultyProfileView(generics.RetrieveUpdateAPIView):
    """
    Get or update faculty profile
    GET/PUT /api/faculty/profile/
    """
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


class FacultyStudentListView(generics.ListAPIView):
    """
    Faculty can view all student profiles for verification
    GET /api/faculty/students/
    """
    permission_classes = (IsAuthenticated, IsFaculty)
    serializer_class = StudentProfileSerializer

    def get_queryset(self):
        return StudentProfile.objects.select_related('user').all()


class FacultyVerifyStudentView(APIView):
    """
    Faculty verifies student profile
    POST /api/faculty/verify-student/
    {
        "student_id": 1,
        "verified": true,
        "remarks": "Profile verified"
    }
    """
    permission_classes = (IsAuthenticated, IsFaculty)

    def post(self, request):
        serializer = StudentVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        student_id = serializer.validated_data['student_id']
        verified = serializer.validated_data['verified']
        
        try:
            user = User.objects.get(id=student_id, role='student')
            user.is_verified = verified
            user.save()
            
            return Response({
                'message': f'Student {"verified" if verified else "unverified"} successfully',
                'user': UserSerializer(user).data
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({
                'error': 'Student not found'
            }, status=status.HTTP_404_NOT_FOUND)


# ============= BOARD MEMBER APIs =============

class BoardMemberProfileView(generics.RetrieveUpdateAPIView):
    """
    Get or update board member profile
    GET/PUT /api/board/profile/
    """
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


class BoardMemberStudentListView(generics.ListAPIView):
    """
    Board member can view all verified students
    GET /api/board/students/
    """
    permission_classes = (IsAuthenticated, IsBoardMember)
    serializer_class = StudentProfileSerializer

    def get_queryset(self):
        return StudentProfile.objects.select_related('user').filter(user__is_verified=True)


class BoardMemberActivateStudentView(APIView):
    """
    Board member activates student account
    POST /api/board/activate-student/
    {
        "student_id": 1,
        "active": true,
        "remarks": "Approved for placements"
    }
    """
    permission_classes = (IsAuthenticated, IsBoardMember)

    def post(self, request):
        serializer = StudentActivationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        student_id = serializer.validated_data['student_id']
        active = serializer.validated_data['active']
        
        try:
            user = User.objects.get(id=student_id, role='student')
            
            # Check if verified first
            if not user.is_verified:
                return Response({
                    'error': 'Student must be verified by faculty before activation'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            user.is_active = active
            user.save()
            
            return Response({
                'message': f'Student {"activated" if active else "deactivated"} successfully',
                'user': UserSerializer(user).data
            }, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({
                'error': 'Student not found'
            }, status=status.HTTP_404_NOT_FOUND)


# ============= ADMIN APIs =============
# Note: Superusers can only be created using 'python manage.py createsuperuser'

class ManageUsersView(generics.ListAPIView):
    """
    List all users (superuser only)
    GET /api/admin/users/
    """
    permission_classes = (IsAuthenticated, IsSuperuser)
    serializer_class = UserSerializer
    queryset = User.objects.all().order_by('-created_at')
