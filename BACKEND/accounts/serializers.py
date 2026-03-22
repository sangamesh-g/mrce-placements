from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from typing import Optional
from .models import User, StudentProfile, FacultyProfile, Department, BoardMemberProfile, HODProfile, VisitorProfile, validate_mrce_email


class StudentRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for student registration with complete profile data"""
    
    # User fields
    mrce_email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        label='Confirm Password'
    )
    
    # Student Profile fields - Personal Information (Required)
    full_name = serializers.CharField(max_length=200, required=True)
    gender = serializers.ChoiceField(choices=['male', 'female', 'other'], required=True)
    date_of_birth = serializers.DateField(required=True)
    phone_number = serializers.CharField(max_length=15, required=True)
    personal_email = serializers.EmailField(required=True)
    
    # Address (Required)
    current_address = serializers.CharField(required=True)
    permanent_address = serializers.CharField(required=True)
    
    # Academic Information (Required)
    department = serializers.CharField(max_length=100, required=True)
    course_name = serializers.CharField(max_length=100, required=True)
    qualification_type = serializers.ChoiceField(choices=['intermediate', 'diploma'], required=True)
    
    # Current Course Performance (Required)
    course_percentage = serializers.DecimalField(max_digits=5, decimal_places=2, required=True)
    cgpa = serializers.DecimalField(max_digits=4, decimal_places=2, required=True)
    sgpa = serializers.DecimalField(max_digits=4, decimal_places=2, required=True)
    
    # Intermediate (12th) - Required only when qualification_type=intermediate
    intermediate_percentage = serializers.DecimalField(max_digits=5, decimal_places=2, required=False, allow_null=True)
    intermediate_board = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    intermediate_year = serializers.IntegerField(required=False, allow_null=True)

    # Diploma - Required only when qualification_type=diploma
    diploma_percentage = serializers.DecimalField(max_digits=5, decimal_places=2, required=False, allow_null=True)
    diploma_board = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    diploma_year = serializers.IntegerField(required=False, allow_null=True)
    
    # 10th - Required
    tenth_percentage = serializers.DecimalField(max_digits=5, decimal_places=2, required=True)
    tenth_board = serializers.CharField(max_length=100, required=True)
    tenth_year = serializers.IntegerField(required=True)
    
    # Performance (Required)
    attendance_percentage = serializers.DecimalField(max_digits=5, decimal_places=2, required=True)
    backlogs_count = serializers.IntegerField(required=True)
    has_active_backlogs = serializers.BooleanField(default=False)
    
    # Batch (Required)
    student_batch_start_year = serializers.IntegerField(required=True)
    student_batch_end_year = serializers.IntegerField(required=True)
    
    # Professional Information (Required)
    technical_skills = serializers.CharField(required=True, help_text='Comma-separated list of skills')
    
    # Internship (Optional)
    internship_company = serializers.CharField(max_length=200, required=False, allow_blank=True, allow_null=True)
    internship_duration = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    internship_description = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    
    # Work Experience (Optional)
    work_experience_company = serializers.CharField(max_length=200, required=False, allow_blank=True, allow_null=True)
    work_experience_role = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    work_experience_duration = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    
    certifications = serializers.CharField(required=False, allow_blank=True, allow_null=True, help_text='List of certifications')

    # Professional Links (Optional)
    linkedin_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)
    github_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)
    project_links = serializers.ListField(
        child=serializers.URLField(),
        required=False,
        allow_empty=True
    )

    # Documents (Required during registration)
    resume_file = serializers.FileField(required=True)
    certificates_files = serializers.FileField(required=True)
    marksheets_files = serializers.FileField(required=True)
    other_documents = serializers.FileField(required=True)
    
    class Meta:
        model = User
        fields = (
            # User fields
            'mrce_email', 'password', 'password2',
            # Personal Information
            'full_name', 'gender', 'date_of_birth', 'phone_number', 'personal_email',
            # Address
            'current_address', 'permanent_address',
            # Academic Information
            'department', 'course_name', 'qualification_type', 'course_percentage', 'cgpa', 'sgpa',
            'intermediate_percentage', 'intermediate_board', 'intermediate_year',
            'diploma_percentage', 'diploma_board', 'diploma_year',
            'tenth_percentage', 'tenth_board', 'tenth_year',
            'attendance_percentage', 'backlogs_count', 'has_active_backlogs',
            'student_batch_start_year', 'student_batch_end_year',
            # Professional Information
            'technical_skills', 'internship_company', 'internship_duration', 'internship_description',
            'work_experience_company', 'work_experience_role', 'work_experience_duration',
            'certifications', 'linkedin_url', 'github_url', 'project_links',
            'resume_file', 'certificates_files', 'marksheets_files', 'other_documents'
        )
    
    def validate_mrce_email(self, value):
        """Validate MRCE email domain"""
        try:
            validate_mrce_email(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(str(e))
        return value.lower()
    
    def validate(self, attrs):
        """Validate password, CGPA ranges and mandatory qualification details."""
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )

        qualification_type = attrs.get('qualification_type')
        intermediate_values = (
            attrs.get('intermediate_percentage'),
            attrs.get('intermediate_board'),
            attrs.get('intermediate_year'),
        )
        diploma_values = (
            attrs.get('diploma_percentage'),
            attrs.get('diploma_board'),
            attrs.get('diploma_year'),
        )

        if qualification_type == 'intermediate':
            if any(value in (None, '') for value in intermediate_values):
                raise serializers.ValidationError({
                    'intermediate': 'Intermediate percentage, board and year are mandatory when qualification type is Intermediate.'
                })
            attrs['diploma_percentage'] = None
            attrs['diploma_board'] = None
            attrs['diploma_year'] = None
        elif qualification_type == 'diploma':
            if any(value in (None, '') for value in diploma_values):
                raise serializers.ValidationError({
                    'diploma': 'Diploma percentage, board and year are mandatory when qualification type is Diploma.'
                })
            attrs['intermediate_percentage'] = None
            attrs['intermediate_board'] = None
            attrs['intermediate_year'] = None
        
        # Validate CGPA/SGPA if provided
        if attrs.get('cgpa') and (attrs['cgpa'] < 0 or attrs['cgpa'] > 10):
            raise serializers.ValidationError({"cgpa": "CGPA must be between 0 and 10"})
        
        if attrs.get('sgpa') and (attrs['sgpa'] < 0 or attrs['sgpa'] > 10):
            raise serializers.ValidationError({"sgpa": "SGPA must be between 0 and 10"})
        
        return attrs
    
    @transaction.atomic
    def create(self, validated_data):
        """Create user and student profile in one transaction"""
        # Extract profile data
        profile_data = {
            'full_name': validated_data.pop('full_name'),
            'gender': validated_data.pop('gender'),
            'date_of_birth': validated_data.pop('date_of_birth'),
            'phone_number': validated_data.pop('phone_number'),
            'personal_email': validated_data.pop('personal_email'),
            'current_address': validated_data.pop('current_address'),
            'permanent_address': validated_data.pop('permanent_address'),
            'department': validated_data.pop('department'),
            'course_name': validated_data.pop('course_name'),
            'qualification_type': validated_data.pop('qualification_type'),
            'course_percentage': validated_data.pop('course_percentage'),
            'cgpa': validated_data.pop('cgpa'),
            'sgpa': validated_data.pop('sgpa'),
            'intermediate_percentage': validated_data.pop('intermediate_percentage'),
            'intermediate_board': validated_data.pop('intermediate_board'),
            'intermediate_year': validated_data.pop('intermediate_year'),
            'diploma_percentage': validated_data.pop('diploma_percentage', None),
            'diploma_board': validated_data.pop('diploma_board', None),
            'diploma_year': validated_data.pop('diploma_year', None),
            'tenth_percentage': validated_data.pop('tenth_percentage'),
            'tenth_board': validated_data.pop('tenth_board'),
            'tenth_year': validated_data.pop('tenth_year'),
            'attendance_percentage': validated_data.pop('attendance_percentage'),
            'backlogs_count': validated_data.pop('backlogs_count'),
            'has_active_backlogs': validated_data.pop('has_active_backlogs', False),
            'student_batch_start_year': validated_data.pop('student_batch_start_year'),
            'student_batch_end_year': validated_data.pop('student_batch_end_year'),
            'technical_skills': validated_data.pop('technical_skills'),
            'internship_company': validated_data.pop('internship_company', None),
            'internship_duration': validated_data.pop('internship_duration', None),
            'internship_description': validated_data.pop('internship_description', None),
            'work_experience_company': validated_data.pop('work_experience_company', None),
            'work_experience_role': validated_data.pop('work_experience_role', None),
            'work_experience_duration': validated_data.pop('work_experience_duration', None),
            'certifications': validated_data.pop('certifications', None),
            'linkedin_url': validated_data.pop('linkedin_url', None),
            'github_url': validated_data.pop('github_url', None),
            'project_links': validated_data.pop('project_links', []),
            'resume_file': validated_data.pop('resume_file'),
            'certificates_files': validated_data.pop('certificates_files'),
            'marksheets_files': validated_data.pop('marksheets_files'),
            'other_documents': validated_data.pop('other_documents'),
        }
        
        # Remove password2
        validated_data.pop('password2')
        
        # Create user with role='student'
        user = User.objects.create_user(
            mrce_email=validated_data['mrce_email'],
            password=validated_data['password'],
            role='student'
        )
        
        # Create student profile
        StudentProfile.objects.create(user=user, **profile_data)
        
        return user


class FacultyRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for faculty registration"""
    
    # User fields
    mrce_email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        label='Confirm Password'
    )
    
    # Faculty Profile fields (Required)
    full_name = serializers.CharField(max_length=200, required=True)
    faculty_id = serializers.CharField(max_length=50, required=True)
    department = serializers.CharField(max_length=100, required=True)
    designation = serializers.CharField(max_length=100, required=True)
    phone_number = serializers.CharField(max_length=15, required=True)
    personal_email = serializers.EmailField(required=True)
    
    class Meta:
        model = User
        fields = (
            'mrce_email', 'password', 'password2',
            'full_name', 'faculty_id', 'department', 'designation',
            'phone_number', 'personal_email'
        )
    
    def validate_mrce_email(self, value):
        """Validate MRCE email domain"""
        try:
            validate_mrce_email(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(str(e))
        return value.lower()
    
    def validate(self, attrs):
        """Validate password match"""
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )
        return attrs
    
    @transaction.atomic
    def create(self, validated_data):
        """Create user and faculty profile in one transaction"""
        # Extract profile data
        profile_data = {
            'full_name': validated_data.pop('full_name'),
            'faculty_id': validated_data.pop('faculty_id'),
            'department': validated_data.pop('department'),
            'designation': validated_data.pop('designation'),
            'phone_number': validated_data.pop('phone_number'),
            'personal_email': validated_data.pop('personal_email'),
        }
        
        # Remove password2
        validated_data.pop('password2')
        
        # Create user with role='faculty'
        user = User.objects.create_user(
            mrce_email=validated_data['mrce_email'],
            password=validated_data['password'],
            role='faculty'
        )
        
        # Create faculty profile
        FacultyProfile.objects.create(user=user, **profile_data)
        
        return user


class BoardMemberRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for board member registration"""
    
    # User fields
    mrce_email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        label='Confirm Password'
    )
    
    # Board Member Profile fields (Required)
    full_name = serializers.CharField(max_length=200, required=True)
    designation = serializers.ChoiceField(
        choices=['tpo', 'principal', 'coordinator', 'cell_member', 'hod', 'dean'],
        required=True
    )
    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(),
        required=False,
        allow_null=True
    )
    phone_number = serializers.CharField(max_length=15, required=True)
    personal_email = serializers.EmailField(required=True)
    
    class Meta:
        model = User
        fields = (
            'mrce_email', 'password', 'password2',
            'full_name', 'designation', 'department', 'phone_number', 'personal_email'
        )
    
    def validate_mrce_email(self, value):
        """Validate MRCE email domain"""
        try:
            validate_mrce_email(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(str(e))
        return value.lower()
    
    def validate(self, attrs):
        """Validate password match"""
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )

        designation = attrs.get('designation')
        if designation in {'tpo', 'principal'} and BoardMemberProfile.objects.filter(designation=designation).exists():
            raise serializers.ValidationError({
                'designation': f"Only one {dict(BoardMemberProfile.DESIGNATION_CHOICES)[designation]} account is allowed."
            })

        if designation == 'hod' and not attrs.get('department'):
            raise serializers.ValidationError(
                {"department": "Department is required for HOD designation."}
            )

        if designation != 'hod' and attrs.get('department') is not None:
            raise serializers.ValidationError(
                {"department": "Only HOD can be assigned to a department."}
            )
        return attrs
    
    @transaction.atomic
    def create(self, validated_data):
        """Create user and board member profile in one transaction"""
        # Extract profile data
        profile_data = {
            'full_name': validated_data.pop('full_name'),
            'designation': validated_data.pop('designation'),
            'department': validated_data.pop('department', None),
            'phone_number': validated_data.pop('phone_number'),
            'personal_email': validated_data.pop('personal_email'),
        }
        
        # Remove password2
        validated_data.pop('password2')
        
        # Create user with role='board_member'
        user = User.objects.create_user(
            mrce_email=validated_data['mrce_email'],
            password=validated_data['password'],
            role='board_member'
        )
        
        # Create board member profile
        BoardMemberProfile.objects.create(user=user, **profile_data)
        
        return user


class VisitorRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for visitor registration"""

    # User fields
    mrce_email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        label='Confirm Password'
    )

    # Visitor Profile fields
    full_name = serializers.CharField(max_length=200, required=True)
    company_name = serializers.CharField(max_length=200, required=True)
    designation = serializers.CharField(max_length=100, required=True)
    phone_number = serializers.CharField(max_length=15, required=True)
    personal_email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = (
            'mrce_email', 'password', 'password2',
            'full_name', 'company_name', 'designation', 'phone_number', 'personal_email'
        )

    def validate_mrce_email(self, value):
        """Normalize visitor login email (any valid domain is allowed)."""
        return value.lower()

    def validate(self, attrs):
        """Validate password match"""
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        """Create user and visitor profile in one transaction"""
        profile_data = {
            'full_name': validated_data.pop('full_name'),
            'company_name': validated_data.pop('company_name'),
            'designation': validated_data.pop('designation'),
            'phone_number': validated_data.pop('phone_number'),
            'personal_email': validated_data.pop('personal_email'),
        }

        validated_data.pop('password2')

        user = User.objects.create_user(
            mrce_email=validated_data['mrce_email'],
            password=validated_data['password'],
            role='visitor'
        )

        VisitorProfile.objects.create(user=user, **profile_data)

        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""

    mrce_email = serializers.EmailField(required=False)
    email = serializers.EmailField(required=False)
    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )

    def validate(self, attrs):
        """Accept login email from either mrce_email or email field."""
        login_email = attrs.get('mrce_email') or attrs.get('email')
        if not login_email:
            raise serializers.ValidationError({
                'mrce_email': 'Provide either mrce_email or email.'
            })
        attrs['mrce_email'] = login_email.lower()
        return attrs


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user details"""

    designation = serializers.SerializerMethodField()

    def get_designation(self, obj) -> Optional[str]:
        if obj.role == 'board_member':
            profile = getattr(obj, 'board_member_profile', None)
            if profile:
                return profile.designation
        return None

    class Meta:
        model = User
        fields = (
            'id', 'mrce_email', 'role', 'designation', 'is_verified', 'is_active',
            'is_superuser', 'placement_student_member', 'placement_faculty_member',
            'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'created_at', 'updated_at')


class StudentProfileSerializer(serializers.ModelSerializer):
    """Serializer for student profile"""
    
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = StudentProfile
        fields = '__all__'
        read_only_fields = ('user', 'created_at', 'updated_at')
    
    def validate_cgpa(self, value):
        """Validate CGPA range"""
        if value and (value < 0 or value > 10):
            raise serializers.ValidationError("CGPA must be between 0 and 10")
        return value
    
    def validate_sgpa(self, value):
        """Validate SGPA range"""
        if value and (value < 0 or value > 10):
            raise serializers.ValidationError("SGPA must be between 0 and 10")
        return value


class StudentProfileCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating student profile"""
    
    class Meta:
        model = StudentProfile
        exclude = ('user', 'created_at', 'updated_at')


class StudentProfileStudentUpdateSerializer(serializers.ModelSerializer):
    """Student can update only evolving fields before passout."""

    linkedin_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)
    github_url = serializers.URLField(required=False, allow_blank=True, allow_null=True)
    project_links = serializers.ListField(
        child=serializers.URLField(),
        required=False,
        allow_empty=True
    )

    class Meta:
        model = StudentProfile
        fields = (
            'resume_file',
            'technical_skills',
            'backlogs_count',
            'has_active_backlogs',
            'course_percentage',
            'cgpa',
            'sgpa',
            'linkedin_url',
            'github_url',
            'project_links',
        )


class StudentPassoutUpdateSerializer(serializers.Serializer):
    """Faculty/HOD marks student passout status."""

    student_id = serializers.IntegerField(required=True)
    is_passed_out = serializers.BooleanField(required=True)
    remarks = serializers.CharField(required=False, allow_blank=True)


class FacultyProfileSerializer(serializers.ModelSerializer):
    """Serializer for faculty profile"""
    
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = FacultyProfile
        fields = '__all__'
        read_only_fields = ('user', 'created_at', 'updated_at')


class FacultyProfileCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating faculty profile"""
    
    class Meta:
        model = FacultyProfile
        exclude = ('user', 'created_at', 'updated_at')


class BoardMemberProfileSerializer(serializers.ModelSerializer):
    """Serializer for board member profile"""
    
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = BoardMemberProfile
        fields = '__all__'
        read_only_fields = ('user', 'created_at', 'updated_at')


class BoardMemberProfileCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating board member profile"""
    
    class Meta:
        model = BoardMemberProfile
        exclude = ('user', 'created_at', 'updated_at')

    def validate(self, attrs):
        designation = attrs.get('designation', getattr(self.instance, 'designation', None))
        department = attrs.get('department', getattr(self.instance, 'department', None))

        if designation == 'hod' and not department:
            raise serializers.ValidationError({'department': 'Department is required for HOD designation.'})
        if designation != 'hod' and department is not None:
            raise serializers.ValidationError({'department': 'Only HOD can be assigned to a department.'})

        return attrs


class VisitorProfileSerializer(serializers.ModelSerializer):
    """Serializer for visitor profile"""

    user = UserSerializer(read_only=True)

    class Meta:
        model = VisitorProfile
        fields = '__all__'
        read_only_fields = ('user', 'created_at', 'updated_at')


class VisitorProfileCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating visitor profile"""

    class Meta:
        model = VisitorProfile
        exclude = ('user', 'created_at', 'updated_at')


class DepartmentSerializer(serializers.ModelSerializer):
    """Serializer for department details."""

    created_by_email = serializers.CharField(source='created_by.mrce_email', read_only=True)

    class Meta:
        model = Department
        fields = ('id', 'name', 'code', 'created_by', 'created_by_email', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_by', 'created_by_email', 'created_at', 'updated_at')


class DepartmentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating departments."""

    class Meta:
        model = Department
        fields = ('name', 'code')


class HODProfileSerializer(serializers.ModelSerializer):
    """Serializer for HOD assignment details."""

    board_member_name = serializers.CharField(source='board_member.full_name', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    department_code = serializers.CharField(source='department.code', read_only=True)
    assigned_by_email = serializers.CharField(source='assigned_by.mrce_email', read_only=True)

    class Meta:
        model = HODProfile
        fields = (
            'id',
            'board_member',
            'board_member_name',
            'department',
            'department_name',
            'department_code',
            'assigned_by',
            'assigned_by_email',
            'assigned_at',
            'updated_at',
        )
        read_only_fields = ('id', 'assigned_by', 'assigned_by_email', 'assigned_at', 'updated_at')


class HODAssignmentSerializer(serializers.Serializer):
    """Serializer to assign or change department HOD."""

    board_member_id = serializers.IntegerField(required=True)
    department_id = serializers.IntegerField(required=True)
