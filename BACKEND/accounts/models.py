from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from django.db.models import Q
from django.utils import timezone


def validate_mrce_email(email):
    """Validate that email ends with @mrce.in"""
    if not email.endswith('@mrce.in'):
        raise ValidationError('Only @mrce.in email addresses are allowed for authentication.')


class CustomUserManager(BaseUserManager):
    """Custom user manager for User model with mrce_email as username"""
    
    def create_user(self, mrce_email, password=None, **extra_fields):
        """Create and return a regular user"""
        if not mrce_email:
            raise ValueError('The MRCE Email field must be set')
        
        mrce_email = self.normalize_email(mrce_email)
        role = extra_fields.get('role')
        # Visitor users can register with their company domain email.
        if role != 'visitor':
            validate_mrce_email(mrce_email)
        
        extra_fields.setdefault('is_active', False)
        extra_fields.setdefault('is_verified', False)
        extra_fields.setdefault('is_superuser', False)
        
        user = self.model(mrce_email=mrce_email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, mrce_email, password=None, **extra_fields):
        """Create and return a superuser"""
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_verified', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', 'board_member')
        
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(mrce_email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Custom User model with MRCE email authentication"""
    
    ROLE_CHOICES = (
        ('student', 'Student'),
        ('faculty', 'Faculty'),
        ('board_member', 'Placement Board Member'),
        ('visitor', 'Visitor'),
    )
    
    id = models.AutoField(primary_key=True)
    mrce_email = models.EmailField(
        unique=True,
        validators=[EmailValidator()],
        help_text='Primary login email address'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    
    # Status fields
    is_verified = models.BooleanField(default=False, help_text='Profile verified by faculty')
    is_active = models.BooleanField(default=False, help_text='Account activated by board member')
    is_superuser = models.BooleanField(default=False, help_text='Full system access')
    
    # Placement participation flags
    placement_student_member = models.BooleanField(
        default=False,
        help_text='Student assists in placement coordination'
    )
    placement_faculty_member = models.BooleanField(
        default=False,
        help_text='Faculty assists in placement coordination'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = CustomUserManager()
    
    USERNAME_FIELD = 'mrce_email'
    REQUIRED_FIELDS = ['role']
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.mrce_email} ({self.get_role_display()})"
    
    @property
    def is_staff(self):
        """Required for admin access"""
        return self.is_superuser


class StudentProfile(models.Model):
    """Detailed profile for student users"""
    
    GENDER_CHOICES = (
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    )

    QUALIFICATION_CHOICES = (
        ('intermediate', 'Intermediate'),
        ('diploma', 'Diploma'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    
    # Personal Information
    full_name = models.CharField(max_length=200)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    date_of_birth = models.DateField()
    phone_number = models.CharField(max_length=15)
    personal_email = models.EmailField(help_text='Personal email for notifications')
    
    # Address
    current_address = models.TextField()
    permanent_address = models.TextField()
    
    # Academic Information
    department = models.CharField(max_length=100)
    course_name = models.CharField(max_length=100)
    qualification_type = models.CharField(max_length=20, choices=QUALIFICATION_CHOICES, default='intermediate')
    course_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    sgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    
    # Intermediate (12th)
    intermediate_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    intermediate_board = models.CharField(max_length=100, null=True, blank=True)
    intermediate_year = models.IntegerField(null=True, blank=True)

    # Diploma
    diploma_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    diploma_board = models.CharField(max_length=100, null=True, blank=True)
    diploma_year = models.IntegerField(null=True, blank=True)
    
    # 10th
    tenth_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    tenth_board = models.CharField(max_length=100)
    tenth_year = models.IntegerField()
    
    # Performance
    attendance_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    backlogs_count = models.IntegerField(default=0)
    has_active_backlogs = models.BooleanField(default=False)
    is_passed_out = models.BooleanField(default=False)
    
    # Batch
    student_batch_start_year = models.IntegerField()
    student_batch_end_year = models.IntegerField()
    
    # Professional Information
    technical_skills = models.TextField(help_text='Comma-separated list of skills')
    
    # Internship
    internship_company = models.CharField(max_length=200, blank=True, null=True)
    internship_duration = models.CharField(max_length=100, blank=True, null=True)
    internship_description = models.TextField(blank=True, null=True)
    
    # Work Experience
    work_experience_company = models.CharField(max_length=200, blank=True, null=True)
    work_experience_role = models.CharField(max_length=100, blank=True, null=True)
    work_experience_duration = models.CharField(max_length=100, blank=True, null=True)
    
    certifications = models.TextField(blank=True, null=True, help_text='List of certifications')

    # Professional Links
    linkedin_url = models.URLField(blank=True, null=True)
    github_url = models.URLField(blank=True, null=True)
    project_links = models.JSONField(default=list, blank=True)
    
    # Documents
    resume_file = models.FileField(upload_to='resumes/', null=True, blank=True)
    certificates_files = models.FileField(upload_to='certificates/', null=True, blank=True)
    marksheets_files = models.FileField(upload_to='marksheets/', null=True, blank=True)
    other_documents = models.FileField(upload_to='documents/', null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Student Profile'
        verbose_name_plural = 'Student Profiles'
    
    def __str__(self):
        return f"{self.full_name} - {self.department}"


class FacultyProfile(models.Model):
    """Profile for faculty users"""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='faculty_profile')
    
    full_name = models.CharField(max_length=200)
    faculty_id = models.CharField(max_length=50, unique=True)
    department = models.CharField(max_length=100)
    designation = models.CharField(max_length=100)
    
    phone_number = models.CharField(max_length=15)
    personal_email = models.EmailField()
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Faculty Profile'
        verbose_name_plural = 'Faculty Profiles'
    
    def __str__(self):
        return f"{self.full_name} - {self.designation}"


class Department(models.Model):
    """Academic department managed by placement board leadership."""

    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_departments'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Department'
        verbose_name_plural = 'Departments'
        ordering = ['code']

    def clean(self):
        """Only TPO/Principal board members can create departments."""
        if self.created_by.role != 'board_member':
            raise ValidationError('Only board members can create departments.')

        try:
            profile = self.created_by.board_member_profile
        except BoardMemberProfile.DoesNotExist:
            raise ValidationError('Board member profile is required to create departments.')

        if profile.designation not in ('tpo', 'principal'):
            raise ValidationError('Only TPO or Principal can create departments.')

    def save(self, *args, **kwargs):
        self.name = self.name.strip()
        self.code = self.code.strip().upper()
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} - {self.name}"


class BoardMemberProfile(models.Model):
    """Profile for placement board members"""
    
    DESIGNATION_CHOICES = (
        ('tpo', 'Training and Placement Officer (TPO)'),
        ('principal', 'Principal'),
        ('coordinator', 'Placement Coordinator'),
        ('cell_member', 'Placement Cell Member'),
        ('hod', 'Head of Department (HOD)'),
        ('dean', 'Dean'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='board_member_profile')
    
    full_name = models.CharField(max_length=200)
    designation = models.CharField(max_length=20, choices=DESIGNATION_CHOICES)
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        related_name='board_members',
        null=True,
        blank=True,
        help_text='Required when designation is HOD.'
    )
    
    phone_number = models.CharField(max_length=15)
    personal_email = models.EmailField()
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Board Member Profile'
        verbose_name_plural = 'Board Member Profiles'
        constraints = [
            models.UniqueConstraint(
                fields=['department'],
                condition=Q(designation='hod'),
                name='unique_hod_per_department',
            ),
        ]

    def clean(self):
        if self.designation == 'hod' and not self.department:
            raise ValidationError({'department': 'Department is required for HOD designation.'})
        if self.designation != 'hod' and self.department is not None:
            raise ValidationError({'department': 'Only HOD can be assigned to a department.'})
        if self.designation in {'tpo', 'principal'}:
            existing = BoardMemberProfile.objects.filter(designation=self.designation).exclude(pk=self.pk)
            if existing.exists():
                raise ValidationError({
                    'designation': f'Only one {self.get_designation_display()} account is allowed.'
                })
    
    def __str__(self):
        return f"{self.full_name} - {self.get_designation_display()}"


class HODProfile(models.Model):
    """Dedicated HOD mapping with one HOD per department."""

    board_member = models.OneToOneField(
        BoardMemberProfile,
        on_delete=models.CASCADE,
        related_name='hod_profile'
    )
    department = models.OneToOneField(
        Department,
        on_delete=models.CASCADE,
        related_name='hod_profile'
    )
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='assigned_hod_profiles'
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'HOD Profile'
        verbose_name_plural = 'HOD Profiles'

    def clean(self):
        if self.board_member.designation != 'hod':
            raise ValidationError({'board_member': 'Selected board member must have HOD designation.'})

        if self.board_member.department_id != self.department_id:
            raise ValidationError({'department': 'HOD department must match board member department.'})

        if self.assigned_by.role != 'board_member':
            raise ValidationError({'assigned_by': 'Only board members can assign HOD profiles.'})

        try:
            assigned_by_profile = self.assigned_by.board_member_profile
        except BoardMemberProfile.DoesNotExist:
            raise ValidationError({'assigned_by': 'Assigner must have a board member profile.'})

        if assigned_by_profile.designation not in ('tpo', 'principal'):
            raise ValidationError({'assigned_by': 'Only TPO or Principal can assign HOD profiles.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"HOD: {self.board_member.full_name} ({self.department.code})"


class VisitorProfile(models.Model):
    """Profile for visitor users"""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='visitor_profile')

    full_name = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200)
    designation = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)
    personal_email = models.EmailField()

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Visitor Profile'
        verbose_name_plural = 'Visitor Profiles'

    def __str__(self):
        return f"{self.full_name} - {self.company_name}"
