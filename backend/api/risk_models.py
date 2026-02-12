"""
Risk-related Django models for the Health Intelligence System.
DailyLog, RiskAssessment, and HealthInsight.
"""

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class DailyLog(models.Model):
    """Daily health log submitted by a user."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_logs')
    
    sleep_hours = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(24)],
        help_text="Hours of sleep"
    )
    water_intake = models.FloatField(
        validators=[MinValueValidator(0)],
        help_text="Glasses of water consumed"
    )
    stress_level = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Stress level 1-10"
    )
    mood = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Mood level 1-10"
    )
    steps = models.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Number of steps taken"
    )
    screen_time = models.FloatField(
        validators=[MinValueValidator(0)],
        help_text="Hours of screen time"
    )
    missed_medication = models.BooleanField(
        default=False,
        help_text="Whether medication was missed today"
    )
    symptoms = models.JSONField(
        default=list,
        blank=True,
        help_text="List of symptom strings"
    )
    
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'daily_logs'
        ordering = ['-created_at']
        # One log per user per day
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(),
                name='unique_daily_log_per_user_per_day'
            )
        ]

    def __str__(self):
        return f"DailyLog for {self.user.username} on {self.created_at.strftime('%Y-%m-%d')}"


class RiskAssessment(models.Model):
    """Computed risk assessment from a daily log."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='risk_assessments')
    daily_log = models.OneToOneField(DailyLog, on_delete=models.CASCADE, related_name='risk_assessment')
    
    burnout_risk = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Burnout risk score 0-100"
    )
    dehydration_risk = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Dehydration risk score 0-100"
    )
    migraine_risk = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Migraine risk score 0-100"
    )
    anxiety_risk = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Anxiety risk score 0-100"
    )
    
    detected_patterns = models.JSONField(
        default=list,
        blank=True,
        help_text="List of detected pattern objects"
    )
    recommendations = models.JSONField(
        default=list,
        blank=True,
        help_text="List of recommendation objects"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'risk_assessments'
        ordering = ['-created_at']

    def __str__(self):
        return f"Risk for {self.user.username}: B={self.burnout_risk} D={self.dehydration_risk} M={self.migraine_risk} A={self.anxiety_risk}"


class HealthInsight(models.Model):
    """Pattern detection results stored as health insights."""
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    TYPE_CHOICES = [
        ('sleep_decline', 'Sleep Decline'),
        ('stress_rising', 'Stress Rising'),
        ('mental_health_alert', 'Mental Health Alert'),
        ('chronic_dehydration', 'Chronic Dehydration'),
        ('medication_adherence', 'Medication Adherence'),
        ('activity_decline', 'Activity Decline'),
        ('recurring_symptoms', 'Recurring Symptoms'),
        ('auto_record', 'Auto Record'),
        ('appointment_linked', 'Appointment Linked'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='health_insights')
    
    insight_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField()
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='medium')
    
    is_acknowledged = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    
    metadata = models.JSONField(default=dict, blank=True, help_text="Additional data about the insight")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'health_insights'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.severity}] {self.title} for {self.user.username}"
