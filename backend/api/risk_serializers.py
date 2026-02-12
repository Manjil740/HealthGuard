"""
Serializers for the Health Intelligence System models.
"""

from rest_framework import serializers
from .risk_models import DailyLog, RiskAssessment, HealthInsight


class DailyLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    risk_assessment = serializers.SerializerMethodField()

    class Meta:
        model = DailyLog
        fields = [
            'id', 'user', 'username',
            'sleep_hours', 'water_intake', 'stress_level', 'mood',
            'steps', 'screen_time', 'missed_medication', 'symptoms',
            'created_at', 'updated_at', 'risk_assessment',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']

    def get_risk_assessment(self, obj):
        if hasattr(obj, 'risk_assessment'):
            try:
                return RiskAssessmentSerializer(obj.risk_assessment).data
            except RiskAssessment.DoesNotExist:
                pass
        return None


class DailyLogCreateSerializer(serializers.Serializer):
    """Serializer for creating a daily log."""
    sleepHours = serializers.FloatField(min_value=0, max_value=24)
    waterIntake = serializers.FloatField(min_value=0)
    stressLevel = serializers.IntegerField(min_value=1, max_value=10)
    mood = serializers.IntegerField(min_value=1, max_value=10)
    steps = serializers.IntegerField(min_value=0)
    screenTime = serializers.FloatField(min_value=0)
    missedMedication = serializers.BooleanField(default=False)
    symptoms = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        default=list
    )


class RiskAssessmentSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = RiskAssessment
        fields = [
            'id', 'user', 'username', 'daily_log',
            'burnout_risk', 'dehydration_risk', 'migraine_risk', 'anxiety_risk',
            'detected_patterns', 'recommendations',
            'created_at',
        ]
        read_only_fields = ['id', 'user', 'created_at']


class HealthInsightSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = HealthInsight
        fields = [
            'id', 'user', 'username',
            'insight_type', 'title', 'description', 'severity',
            'is_acknowledged', 'acknowledged_at', 'metadata',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class RiskSimulationRequestSerializer(serializers.Serializer):
    """Input for risk simulation."""
    currentHabits = serializers.DictField(required=True)
    projectedBehavior = serializers.DictField(required=True)


class TrendDataSerializer(serializers.Serializer):
    """Response format for trend data."""
    date = serializers.DateField()
    sleepHours = serializers.FloatField()
    waterIntake = serializers.FloatField()
    stressLevel = serializers.IntegerField()
    mood = serializers.IntegerField()
    steps = serializers.IntegerField()
    screenTime = serializers.FloatField()
    burnoutRisk = serializers.IntegerField(required=False)
    dehydrationRisk = serializers.IntegerField(required=False)
    migraineRisk = serializers.IntegerField(required=False)
    anxietyRisk = serializers.IntegerField(required=False)
