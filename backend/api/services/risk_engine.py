"""
Risk Engine Service
Weighted rule-based scoring system for calculating health risk scores.
Accepts daily health log data and returns structured risk assessments
with detected patterns and actionable recommendations.
"""

from datetime import timedelta
from django.utils import timezone


class RiskEngine:
    """
    Calculates health risk scores using weighted rule-based logic.
    
    Risk categories:
    - Burnout Risk: sleep, stress, screen time, mood, missed meds
    - Dehydration Risk: water intake, headache symptom, exercise/steps
    - Migraine Risk: headache symptom, screen time, stress, sleep
    - Anxiety Risk: stress level, mood, sleep, stress trend
    """

    # Thresholds
    SLEEP_LOW = 6.0
    SLEEP_VERY_LOW = 4.5
    WATER_LOW = 4
    WATER_VERY_LOW = 2
    STRESS_HIGH = 7
    STRESS_VERY_HIGH = 9
    MOOD_LOW = 4
    MOOD_VERY_LOW = 2
    STEPS_LOW = 3000
    SCREEN_HIGH = 8
    SCREEN_VERY_HIGH = 12

    def calculate_risks(self, current_log, recent_logs=None):
        """
        Calculate all risk scores from a daily log entry.
        
        Args:
            current_log: dict with keys: sleepHours, waterIntake, stressLevel,
                         mood, steps, screenTime, missedMedication, symptoms
            recent_logs: list of previous daily log dicts (ordered oldest→newest)
                         for trend analysis
        
        Returns:
            dict with burnoutRisk, dehydrationRisk, migraineRisk, anxietyRisk,
                 detectedPatterns, recommendations
        """
        if recent_logs is None:
            recent_logs = []

        sleep = float(current_log.get('sleepHours', 7))
        water = float(current_log.get('waterIntake', 8))
        stress = int(current_log.get('stressLevel', 5))
        mood = int(current_log.get('mood', 5))
        steps = int(current_log.get('steps', 5000))
        screen_time = float(current_log.get('screenTime', 4))
        missed_med = bool(current_log.get('missedMedication', False))
        symptoms = current_log.get('symptoms', [])
        if isinstance(symptoms, str):
            symptoms = [s.strip() for s in symptoms.split(',') if s.strip()]

        symptoms_lower = [s.lower() for s in symptoms]

        # ── Burnout Risk ──
        burnout = 0
        if sleep <= self.SLEEP_VERY_LOW:
            burnout += 30
        elif sleep <= self.SLEEP_LOW:
            burnout += 18
        if stress >= self.STRESS_VERY_HIGH:
            burnout += 30
        elif stress >= self.STRESS_HIGH:
            burnout += 20
        if screen_time >= self.SCREEN_VERY_HIGH:
            burnout += 15
        elif screen_time >= self.SCREEN_HIGH:
            burnout += 10
        if mood <= self.MOOD_VERY_LOW:
            burnout += 15
        elif mood <= self.MOOD_LOW:
            burnout += 10
        if missed_med:
            burnout += 10
        # Compound: low sleep + high stress synergy
        if sleep <= self.SLEEP_LOW and stress >= self.STRESS_HIGH:
            burnout += 12
        burnout = min(burnout, 100)

        # ── Dehydration Risk ──
        dehydration = 0
        if water <= self.WATER_VERY_LOW:
            dehydration += 35
        elif water <= self.WATER_LOW:
            dehydration += 20
        if 'headache' in symptoms_lower:
            dehydration += 25
        if 'dry mouth' in symptoms_lower or 'dry skin' in symptoms_lower:
            dehydration += 15
        if steps < self.STEPS_LOW:
            dehydration += 5  # sedentary might mask dehydration
        if 'fatigue' in symptoms_lower:
            dehydration += 10
        # Compound: low water + headache
        if water <= self.WATER_LOW and 'headache' in symptoms_lower:
            dehydration += 15
        dehydration = min(dehydration, 100)

        # ── Migraine Risk ──
        migraine = 0
        if 'headache' in symptoms_lower:
            migraine += 30
        if 'migraine' in symptoms_lower:
            migraine += 20
        if screen_time >= self.SCREEN_VERY_HIGH:
            migraine += 20
        elif screen_time >= self.SCREEN_HIGH:
            migraine += 12
        if stress >= self.STRESS_VERY_HIGH:
            migraine += 15
        elif stress >= self.STRESS_HIGH:
            migraine += 10
        if sleep <= self.SLEEP_VERY_LOW:
            migraine += 15
        elif sleep <= self.SLEEP_LOW:
            migraine += 8
        if 'nausea' in symptoms_lower:
            migraine += 10
        if 'light sensitivity' in symptoms_lower:
            migraine += 10
        migraine = min(migraine, 100)

        # ── Anxiety Risk ──
        anxiety = 0
        if stress >= self.STRESS_VERY_HIGH:
            anxiety += 30
        elif stress >= self.STRESS_HIGH:
            anxiety += 20
        if mood <= self.MOOD_VERY_LOW:
            anxiety += 25
        elif mood <= self.MOOD_LOW:
            anxiety += 15
        if sleep <= self.SLEEP_VERY_LOW:
            anxiety += 15
        elif sleep <= self.SLEEP_LOW:
            anxiety += 10
        if 'anxiety' in symptoms_lower or 'panic' in symptoms_lower:
            anxiety += 15
        if 'insomnia' in symptoms_lower:
            anxiety += 10

        # Trend analysis: 3 days of consecutive stress > 7
        if len(recent_logs) >= 2:
            stress_values = [int(l.get('stressLevel', 5)) for l in recent_logs[-2:]] + [stress]
            if all(s >= self.STRESS_HIGH for s in stress_values):
                anxiety += 20
        anxiety = min(anxiety, 100)

        # ── Pattern Detection ──
        detected_patterns = self._detect_patterns(current_log, recent_logs, symptoms_lower)

        # ── Recommendations ──
        recommendations = self._generate_recommendations(
            burnout, dehydration, migraine, anxiety,
            current_log, symptoms_lower
        )

        return {
            'burnoutRisk': burnout,
            'dehydrationRisk': dehydration,
            'migraineRisk': migraine,
            'anxietyRisk': anxiety,
            'detectedPatterns': detected_patterns,
            'recommendations': recommendations,
        }

    def _detect_patterns(self, current_log, recent_logs, symptoms_lower):
        """Detect health patterns from recent log history."""
        patterns = []

        if not recent_logs:
            return patterns

        sleep = float(current_log.get('sleepHours', 7))
        stress = int(current_log.get('stressLevel', 5))
        mood = int(current_log.get('mood', 5))

        # Sleep dropping 20% over 3 days
        if len(recent_logs) >= 2:
            sleep_values = [float(l.get('sleepHours', 7)) for l in recent_logs[-2:]] + [sleep]
            if sleep_values[0] > 0:
                drop_pct = (sleep_values[0] - sleep_values[-1]) / sleep_values[0] * 100
                if drop_pct >= 20:
                    patterns.append({
                        'type': 'sleep_decline',
                        'title': 'Declining Sleep Pattern',
                        'description': f'Your sleep dropped {drop_pct:.0f}% over the last 3 days ({sleep_values[0]:.1f}h → {sleep_values[-1]:.1f}h)',
                        'severity': 'high' if drop_pct >= 35 else 'medium',
                    })

        # Stress rising 3 consecutive days
        if len(recent_logs) >= 2:
            stress_values = [int(l.get('stressLevel', 5)) for l in recent_logs[-2:]] + [stress]
            if all(stress_values[i] < stress_values[i+1] for i in range(len(stress_values)-1)):
                patterns.append({
                    'type': 'stress_rising',
                    'title': 'Rising Stress Trend',
                    'description': f'Stress has been increasing for 3 consecutive days ({stress_values[0]} → {stress_values[-1]})',
                    'severity': 'high' if stress >= self.STRESS_HIGH else 'medium',
                })

        # Mood below 4 for 3+ days
        if len(recent_logs) >= 2:
            mood_values = [int(l.get('mood', 5)) for l in recent_logs[-2:]] + [mood]
            if all(m < 4 for m in mood_values):
                patterns.append({
                    'type': 'mental_health_alert',
                    'title': 'Mental Health Alert',
                    'description': 'Your mood has remained below 4 for 3 consecutive days. Consider talking to a professional.',
                    'severity': 'critical',
                })

        # Consecutive missed medications
        if len(recent_logs) >= 1:
            missed_values = [bool(l.get('missedMedication', False)) for l in recent_logs[-2:]]
            missed_values.append(bool(current_log.get('missedMedication', False)))
            if sum(missed_values) >= 2:
                patterns.append({
                    'type': 'medication_adherence',
                    'title': 'Medication Adherence Warning',
                    'description': f'You have missed medication {sum(missed_values)} out of the last {len(missed_values)} days.',
                    'severity': 'high',
                })

        # Recurring symptoms
        if len(recent_logs) >= 2:
            all_symptom_lists = [
                [s.lower() for s in (l.get('symptoms', []) if isinstance(l.get('symptoms', []), list) else [x.strip() for x in l.get('symptoms', '').split(',') if x.strip()])]
                for l in recent_logs[-2:]
            ]
            all_symptom_lists.append(symptoms_lower)
            if all_symptom_lists:
                common = set(all_symptom_lists[0])
                for sl in all_symptom_lists[1:]:
                    common &= set(sl)
                if common:
                    patterns.append({
                        'type': 'recurring_symptoms',
                        'title': 'Recurring Symptoms Detected',
                        'description': f'The following symptoms have persisted for {len(all_symptom_lists)} days: {", ".join(common)}',
                        'severity': 'medium',
                    })

        return patterns

    def _generate_recommendations(self, burnout, dehydration, migraine, anxiety, log, symptoms_lower):
        """Generate actionable recommendations based on risk scores."""
        recommendations = []

        if burnout >= 70:
            recommendations.append({
                'category': 'burnout',
                'priority': 'high',
                'title': 'High Burnout Risk',
                'action': 'Take a break. Prioritize 7-8 hours of sleep tonight and reduce screen time. Consider a short walk or meditation.',
            })
        elif burnout >= 40:
            recommendations.append({
                'category': 'burnout',
                'priority': 'medium',
                'title': 'Moderate Burnout Risk',
                'action': 'Monitor your stress levels. Try to wind down earlier tonight and limit screen time before bed.',
            })

        if dehydration >= 70:
            recommendations.append({
                'category': 'hydration',
                'priority': 'high',
                'title': 'High Dehydration Risk',
                'action': f'Drink at least {max(8 - int(log.get("waterIntake", 0)), 3)} more glasses of water today. Set hourly hydration reminders.',
            })
        elif dehydration >= 40:
            recommendations.append({
                'category': 'hydration',
                'priority': 'medium',
                'title': 'Increase Water Intake',
                'action': 'Aim for 8 glasses of water today. Keep a water bottle nearby.',
            })

        if migraine >= 70:
            recommendations.append({
                'category': 'migraine',
                'priority': 'high',
                'title': 'High Migraine Risk',
                'action': 'Reduce screen brightness, take regular breaks (20-20-20 rule), and consider taking preventive medication.',
            })
        elif migraine >= 40:
            recommendations.append({
                'category': 'migraine',
                'priority': 'medium',
                'title': 'Moderate Migraine Risk',
                'action': 'Watch your screen time and stay hydrated. Avoid bright lights if possible.',
            })

        if anxiety >= 70:
            recommendations.append({
                'category': 'anxiety',
                'priority': 'high',
                'title': 'High Anxiety Risk',
                'action': 'Practice deep breathing exercises. Consider talking to a mental health professional. Limit caffeine intake.',
            })
        elif anxiety >= 40:
            recommendations.append({
                'category': 'anxiety',
                'priority': 'medium',
                'title': 'Moderate Anxiety Risk',
                'action': 'Try a 10-minute mindfulness session. Journaling may help process your thoughts.',
            })

        # General positive recommendation when risks are low
        all_low = all(r < 30 for r in [burnout, dehydration, migraine, anxiety])
        if all_low:
            recommendations.append({
                'category': 'general',
                'priority': 'low',
                'title': 'Looking Good!',
                'action': 'Your health indicators are looking great. Keep up the good habits!',
            })

        return recommendations


# Singleton instance
risk_engine = RiskEngine()
