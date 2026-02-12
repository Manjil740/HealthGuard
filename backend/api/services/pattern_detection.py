"""
Pattern Detection Service
Analyzes daily health logs over time to detect significant health patterns
and stores them as HealthInsight records.
"""

from datetime import timedelta
from django.utils import timezone


class PatternDetector:
    """
    Analyzes a sequence of daily logs to detect multi-day patterns
    and generate HealthInsight records.
    """

    def detect_all_patterns(self, daily_logs):
        """
        Run all pattern detection checks on a list of DailyLog model instances.
        
        Args:
            daily_logs: QuerySet or list of DailyLog instances, ordered oldest→newest
        
        Returns:
            list of pattern dicts with keys: type, title, description, severity
        """
        if len(daily_logs) < 2:
            return []

        patterns = []

        logs_data = []
        for log in daily_logs:
            symptoms = log.symptoms if isinstance(log.symptoms, list) else []
            logs_data.append({
                'sleepHours': float(log.sleep_hours),
                'waterIntake': float(log.water_intake),
                'stressLevel': int(log.stress_level),
                'mood': int(log.mood),
                'steps': int(log.steps),
                'screenTime': float(log.screen_time),
                'missedMedication': bool(log.missed_medication),
                'symptoms': symptoms,
                'date': log.created_at,
            })

        patterns.extend(self._check_sleep_decline(logs_data))
        patterns.extend(self._check_stress_trend(logs_data))
        patterns.extend(self._check_mood_alert(logs_data))
        patterns.extend(self._check_hydration_pattern(logs_data))
        patterns.extend(self._check_medication_adherence(logs_data))
        patterns.extend(self._check_activity_decline(logs_data))

        return patterns

    def _check_sleep_decline(self, logs_data):
        """Sleep drops ≥20% over last 3 days."""
        patterns = []
        if len(logs_data) < 3:
            return patterns

        recent = logs_data[-3:]
        sleep_vals = [d['sleepHours'] for d in recent]

        if sleep_vals[0] > 0:
            drop = (sleep_vals[0] - sleep_vals[-1]) / sleep_vals[0] * 100
            if drop >= 20:
                patterns.append({
                    'type': 'sleep_decline',
                    'title': 'Declining Sleep Pattern',
                    'description': f'Sleep dropped {drop:.0f}% over the last 3 days ({sleep_vals[0]:.1f}h → {sleep_vals[-1]:.1f}h). Consider improving sleep hygiene.',
                    'severity': 'critical' if drop >= 40 else 'high',
                })
        return patterns

    def _check_stress_trend(self, logs_data):
        """Stress rising for 3 consecutive days."""
        patterns = []
        if len(logs_data) < 3:
            return patterns

        recent = logs_data[-3:]
        stress_vals = [d['stressLevel'] for d in recent]

        if all(stress_vals[i] < stress_vals[i+1] for i in range(len(stress_vals)-1)):
            patterns.append({
                'type': 'stress_rising',
                'title': 'Rising Stress Trend',
                'description': f'Stress has increased for 3 consecutive days ({stress_vals[0]} → {stress_vals[-1]}). Take action to manage stress.',
                'severity': 'critical' if stress_vals[-1] >= 9 else 'high',
            })
        return patterns

    def _check_mood_alert(self, logs_data):
        """Mood below 4 for 3+ consecutive days."""
        patterns = []
        if len(logs_data) < 3:
            return patterns

        recent = logs_data[-3:]
        mood_vals = [d['mood'] for d in recent]

        if all(m < 4 for m in mood_vals):
            patterns.append({
                'type': 'mental_health_alert',
                'title': 'Mental Health Alert',
                'description': 'Mood has been consistently low for 3+ days. Please consider speaking with a healthcare professional.',
                'severity': 'critical',
            })
        return patterns

    def _check_hydration_pattern(self, logs_data):
        """Consistently low water intake."""
        patterns = []
        if len(logs_data) < 3:
            return patterns

        recent = logs_data[-3:]
        water_vals = [d['waterIntake'] for d in recent]

        if all(w < 4 for w in water_vals):
            patterns.append({
                'type': 'chronic_dehydration',
                'title': 'Chronic Dehydration Pattern',
                'description': f'Water intake has been below 4 glasses for {len(recent)} consecutive days. This can impact energy and cognition.',
                'severity': 'high',
            })
        return patterns

    def _check_medication_adherence(self, logs_data):
        """Missing medication for 2+ consecutive days."""
        patterns = []
        if len(logs_data) < 2:
            return patterns

        recent = logs_data[-3:] if len(logs_data) >= 3 else logs_data[-2:]
        missed = [d['missedMedication'] for d in recent]

        consecutive_missed = 0
        for m in reversed(missed):
            if m:
                consecutive_missed += 1
            else:
                break

        if consecutive_missed >= 2:
            patterns.append({
                'type': 'medication_adherence',
                'title': 'Medication Adherence Warning',
                'description': f'Medication has been missed for {consecutive_missed} consecutive days. Please set reminders.',
                'severity': 'high',
            })
        return patterns

    def _check_activity_decline(self, logs_data):
        """Steps declining significantly over several days."""
        patterns = []
        if len(logs_data) < 3:
            return patterns

        recent = logs_data[-3:]
        steps_vals = [d['steps'] for d in recent]

        if steps_vals[0] > 0:
            drop = (steps_vals[0] - steps_vals[-1]) / steps_vals[0] * 100
            if drop >= 40 and steps_vals[-1] < 3000:
                patterns.append({
                    'type': 'activity_decline',
                    'title': 'Activity Level Declining',
                    'description': f'Daily steps dropped {drop:.0f}% over the last 3 days. Consider increasing physical activity.',
                    'severity': 'medium',
                })
        return patterns


# Singleton
pattern_detector = PatternDetector()
