"""
API views for the Health Intelligence System.
Handles daily logs, risk assessments, health insights, and simulation.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from datetime import timedelta

from .risk_models import DailyLog, RiskAssessment, HealthInsight
from .risk_serializers import (
    DailyLogSerializer, DailyLogCreateSerializer,
    RiskAssessmentSerializer, HealthInsightSerializer,
    RiskSimulationRequestSerializer,
)
from .services.risk_engine import risk_engine
from .services.pattern_detection import pattern_detector
from .services.risk_simulation import risk_simulator


class DailyLogViewSet(viewsets.ModelViewSet):
    """Daily health log management."""
    serializer_class = DailyLogSerializer
    permission_classes = [AllowAny]  # AllowAny for demo mode compatibility

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return DailyLog.objects.filter(user=self.request.user)
        return DailyLog.objects.none()

    def create(self, request):
        """
        Submit a daily log.
        Stores the log, runs the risk engine, stores risk assessment,
        runs pattern detection, and stores health insights.
        """
        create_serializer = DailyLogCreateSerializer(data=request.data)
        if not create_serializer.is_valid():
            return Response(create_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = create_serializer.validated_data
        user = request.user

        # Create DailyLog
        daily_log = DailyLog.objects.create(
            user=user,
            sleep_hours=data['sleepHours'],
            water_intake=data['waterIntake'],
            stress_level=data['stressLevel'],
            mood=data['mood'],
            steps=data['steps'],
            screen_time=data['screenTime'],
            missed_medication=data.get('missedMedication', False),
            symptoms=data.get('symptoms', []),
        )

        # Get recent logs for trend analysis
        recent_logs_qs = DailyLog.objects.filter(
            user=user
        ).exclude(id=daily_log.id).order_by('created_at')[:7]

        recent_logs_data = []
        for log in recent_logs_qs:
            recent_logs_data.append({
                'sleepHours': log.sleep_hours,
                'waterIntake': log.water_intake,
                'stressLevel': log.stress_level,
                'mood': log.mood,
                'steps': log.steps,
                'screenTime': log.screen_time,
                'missedMedication': log.missed_medication,
                'symptoms': log.symptoms if isinstance(log.symptoms, list) else [],
            })

        # Run risk engine
        current_log_data = {
            'sleepHours': data['sleepHours'],
            'waterIntake': data['waterIntake'],
            'stressLevel': data['stressLevel'],
            'mood': data['mood'],
            'steps': data['steps'],
            'screenTime': data['screenTime'],
            'missedMedication': data.get('missedMedication', False),
            'symptoms': data.get('symptoms', []),
        }
        risk_result = risk_engine.calculate_risks(current_log_data, recent_logs_data)

        # Store risk assessment
        risk_assessment = RiskAssessment.objects.create(
            user=user,
            daily_log=daily_log,
            burnout_risk=risk_result['burnoutRisk'],
            dehydration_risk=risk_result['dehydrationRisk'],
            migraine_risk=risk_result['migraineRisk'],
            anxiety_risk=risk_result['anxietyRisk'],
            detected_patterns=risk_result['detectedPatterns'],
            recommendations=risk_result['recommendations'],
        )

        # Run pattern detection on recent + current logs
        all_logs = list(recent_logs_qs) + [daily_log]
        if len(all_logs) >= 3:
            patterns = pattern_detector.detect_all_patterns(all_logs)
            for pattern in patterns:
                # Avoid duplicate insights for the same pattern type on the same day
                today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
                existing = HealthInsight.objects.filter(
                    user=user,
                    insight_type=pattern['type'],
                    created_at__gte=today_start,
                ).exists()
                if not existing:
                    HealthInsight.objects.create(
                        user=user,
                        insight_type=pattern['type'],
                        title=pattern['title'],
                        description=pattern['description'],
                        severity=pattern['severity'],
                    )

            # Auto-create health record warning for critical patterns
            critical_patterns = [p for p in patterns if p.get('severity') == 'critical']
            if critical_patterns:
                self._auto_create_health_record(user, critical_patterns, risk_result)

        # Return the daily log with risk assessment
        response_serializer = DailyLogSerializer(daily_log)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)

    def _auto_create_health_record(self, user, patterns, risk_result):
        """Auto-create a medical record for critical health patterns."""
        try:
            from .models import MedicalRecord
            pattern_summary = '; '.join([f"{p['title']}: {p['description']}" for p in patterns])
            MedicalRecord.objects.create(
                patient=user,
                title='⚠️ Auto-Generated: Critical Health Pattern Detected',
                description=f"The predictive health engine has detected critical patterns:\n\n{pattern_summary}",
                diagnosis=f"Risk Scores - Burnout: {risk_result['burnoutRisk']}%, Dehydration: {risk_result['dehydrationRisk']}%, Migraine: {risk_result['migraineRisk']}%, Anxiety: {risk_result['anxietyRisk']}%",
                symptoms=', '.join([p['title'] for p in patterns]),
            )
        except Exception:
            pass  # Non-critical, don't fail the request

    @action(detail=False, methods=['get'])
    def trends(self, request):
        """Get daily log trends with risk scores."""
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)

        logs = DailyLog.objects.filter(
            user=request.user,
            created_at__gte=start_date,
        ).select_related('risk_assessment').order_by('created_at')

        trend_data = []
        for log in logs:
            entry = {
                'date': log.created_at.strftime('%Y-%m-%d'),
                'sleepHours': log.sleep_hours,
                'waterIntake': log.water_intake,
                'stressLevel': log.stress_level,
                'mood': log.mood,
                'steps': log.steps,
                'screenTime': log.screen_time,
            }
            try:
                ra = log.risk_assessment
                entry['burnoutRisk'] = ra.burnout_risk
                entry['dehydrationRisk'] = ra.dehydration_risk
                entry['migraineRisk'] = ra.migraine_risk
                entry['anxietyRisk'] = ra.anxiety_risk
            except RiskAssessment.DoesNotExist:
                pass
            trend_data.append(entry)

        return Response(trend_data)


class RiskAssessmentViewSet(viewsets.ReadOnlyModelViewSet):
    """Risk assessment read-only management."""
    serializer_class = RiskAssessmentSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return RiskAssessment.objects.filter(user=self.request.user)
        return RiskAssessment.objects.none()

    @action(detail=False, methods=['get'])
    def latest(self, request):
        """Get the latest risk assessment."""
        if not request.user.is_authenticated:
            return Response({'detail': 'Not authenticated'}, status=status.HTTP_401_UNAUTHORIZED)
        assessment = RiskAssessment.objects.filter(user=request.user).first()
        if not assessment:
            return Response({
                'burnout_risk': 0,
                'dehydration_risk': 0,
                'migraine_risk': 0,
                'anxiety_risk': 0,
                'detected_patterns': [],
                'recommendations': [],
            })
        serializer = self.get_serializer(assessment)
        return Response(serializer.data)


class HealthInsightViewSet(viewsets.ModelViewSet):
    """Health insights management."""
    serializer_class = HealthInsightSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return HealthInsight.objects.filter(user=self.request.user)
        return HealthInsight.objects.none()

    @action(detail=True, methods=['post'])
    def acknowledge(self, request, pk=None):
        """Acknowledge a health insight."""
        insight = self.get_object()
        insight.is_acknowledged = True
        insight.acknowledged_at = timezone.now()
        insight.save()
        serializer = self.get_serializer(insight)
        return Response(serializer.data)


@api_view(['POST'])
@permission_classes([AllowAny])
def simulate_risk(request):
    """
    Simulate future risk projections.
    
    Input:
    {
        "currentHabits": { sleepHours, waterIntake, stressLevel, mood, steps, screenTime, missedMedication, symptoms },
        "projectedBehavior": { sleepHours, waterIntake, stressLevel, mood, steps, screenTime, missedMedication, symptoms }
    }
    """
    serializer = RiskSimulationRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data

    # Get recent logs for additional context if user is authenticated
    recent_logs_data = []
    if request.user.is_authenticated:
        recent_logs_qs = DailyLog.objects.filter(
            user=request.user
        ).order_by('created_at')[:7]
        for log in recent_logs_qs:
            recent_logs_data.append({
                'sleepHours': log.sleep_hours,
                'waterIntake': log.water_intake,
                'stressLevel': log.stress_level,
                'mood': log.mood,
                'steps': log.steps,
                'screenTime': log.screen_time,
                'missedMedication': log.missed_medication,
                'symptoms': log.symptoms if isinstance(log.symptoms, list) else [],
            })

    result = risk_simulator.simulate(
        current_habits=data['currentHabits'],
        projected_behavior=data['projectedBehavior'],
        recent_logs=recent_logs_data,
    )

    return Response(result)
