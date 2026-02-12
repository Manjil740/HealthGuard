from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    UserProfile, MedicalRecord, Prescription, Medication,
    MedicineReminder, Appointment, HealthMetric, DietPlan,
    AIConsultation, EmergencyContact, DoctorReview
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    age = serializers.SerializerMethodField()
    
    class Meta:
        model = UserProfile
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']
    
    def get_age(self, obj):
        if obj.date_of_birth:
            from datetime import date
            today = date.today()
            return today.year - obj.date_of_birth.year - (
                (today.month, today.day) < (obj.date_of_birth.month, obj.date_of_birth.day)
            )
        return None


class MedicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Medication
        fields = '__all__'
        read_only_fields = ['created_at']


class PrescriptionSerializer(serializers.ModelSerializer):
    medications = MedicationSerializer(many=True, read_only=True)
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.get_full_name', read_only=True)
    
    class Meta:
        model = Prescription
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class MedicalRecordSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    recorded_by_name = serializers.CharField(source='recorded_by.get_full_name', read_only=True)
    
    class Meta:
        model = MedicalRecord
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class MedicineReminderSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    
    class Meta:
        model = MedicineReminder
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.get_full_name', read_only=True)
    
    class Meta:
        model = Appointment
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class HealthMetricSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    
    class Meta:
        model = HealthMetric
        fields = '__all__'
        read_only_fields = ['created_at']


class DietPlanSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = DietPlan
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class AIConsultationSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    
    class Meta:
        model = AIConsultation
        fields = '__all__'
        read_only_fields = ['created_at', 'ai_response', 'confidence_score']


class EmergencyContactSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    
    class Meta:
        model = EmergencyContact
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class DoctorReviewSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    doctor_name = serializers.CharField(source='doctor.get_full_name', read_only=True)
    
    class Meta:
        model = DoctorReview
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


# Request/Response serializers for AI consultations
class AIConsultationRequestSerializer(serializers.Serializer):
    symptoms = serializers.CharField(required=True)
    patient_message = serializers.CharField(required=True)
    medical_history = serializers.CharField(required=False, allow_blank=True)
    current_medications = serializers.CharField(required=False, allow_blank=True)


class PrescriptionAnalysisRequestSerializer(serializers.Serializer):
    prescription_text = serializers.CharField(required=True)


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    
    # Profile fields
    phone = serializers.CharField(required=True, max_length=15)
    gender = serializers.ChoiceField(choices=UserProfile.GENDER_CHOICES, required=True)
    date_of_birth = serializers.DateField(required=True)
    blood_group = serializers.ChoiceField(choices=UserProfile.BLOOD_GROUP_CHOICES, required=False, allow_blank=True)
    height = serializers.FloatField(required=False)
    weight = serializers.FloatField(required=False)
    
    class Meta:
        model = User
        fields = ('username', 'password', 'email', 'first_name', 'last_name', 
                 'phone', 'gender', 'date_of_birth', 'blood_group', 'height', 'weight')
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value
    
    def create(self, validated_data):
        # Extract profile data
        profile_data = {
            'phone': validated_data.pop('phone', ''),
            'gender': validated_data.pop('gender', ''),
            'date_of_birth': validated_data.pop('date_of_birth', None),
            'blood_group': validated_data.pop('blood_group', ''),
            'height': validated_data.pop('height', None),
            'weight': validated_data.pop('weight', None),
            'user_type': 'patient'  # Default to patient for public registration
        }
        
        # Create user
        user = User.objects.create_user(
            username=validated_data['email'], # Use email as username
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name']
        )
        
        # Create or update profile
        UserProfile.objects.update_or_create(
            user=user,
            defaults=profile_data
        )
        
        return user