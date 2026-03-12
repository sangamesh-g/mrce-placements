from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from .models import User, StudentProfile, FacultyProfile, BoardMemberProfile, validate_mrce_email


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for user registration with MRCE email validation"""
    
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
    
    class Meta:
        model = User
        fields = ('mrce_email', 'password', 'password2', 'role')
        extra_kwargs = {
            'role': {'required': True}
        }
    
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
    
    def create(self, validated_data):
        """Create user account"""
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    
    mrce_email = serializers.EmailField(required=True)
    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'}
    )


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user details"""
    
    class Meta:
        model = User
        fields = (
            'id', 'mrce_email', 'role', 'is_verified', 'is_active',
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


class StudentVerificationSerializer(serializers.Serializer):
    """Serializer for faculty to verify student profile"""
    
    student_id = serializers.IntegerField(required=True)
    verified = serializers.BooleanField(required=True)
    remarks = serializers.CharField(required=False, allow_blank=True)


class StudentActivationSerializer(serializers.Serializer):
    """Serializer for board member to activate student"""
    
    student_id = serializers.IntegerField(required=True)
    active = serializers.BooleanField(required=True)
    remarks = serializers.CharField(required=False, allow_blank=True)


class PromoteSuperuserSerializer(serializers.Serializer):
    """Serializer for promoting user to superuser"""
    
    user_id = serializers.IntegerField(required=True)
    promote = serializers.BooleanField(required=True)


class LoginSerializer(serializers.Serializer):
    """
    Serializer for user login
    """
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)
