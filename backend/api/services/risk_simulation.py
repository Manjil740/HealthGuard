"""
Risk Simulation Service
Simulates future health risk scores based on current habits
and projected behavior changes over 7 and 30 day periods.
"""

from .risk_engine import risk_engine


class RiskSimulator:
    """
    Projects future risk scores by simulating daily logs
    based on user-provided projected behaviors.
    """

    def simulate(self, current_habits, projected_behavior, recent_logs=None):
        """
        Simulate risk projections for 7 and 30 days.
        
        Args:
            current_habits: dict with current daily averages
            projected_behavior: dict with projected daily values
            recent_logs: list of recent log dicts for trend context
        
        Returns:
            dict with 7-day and 30-day risk projections
        """
        if recent_logs is None:
            recent_logs = []

        # Calculate current risk baseline
        current_risk = risk_engine.calculate_risks(current_habits, recent_logs)

        # Build projected log with a blend toward projected behavior
        projected_log_7d = self._blend_habits(current_habits, projected_behavior, blend_factor=0.7)
        projected_log_30d = self._blend_habits(current_habits, projected_behavior, blend_factor=1.0)

        # Build simulated recent logs for trend context
        # For 7-day: simulate 3 days of gradual change
        sim_recent_7d = self._build_simulated_history(current_habits, projected_behavior, days=3, blend_max=0.5)
        risk_7d = risk_engine.calculate_risks(projected_log_7d, sim_recent_7d)

        # For 30-day: simulate with full projected behavior
        sim_recent_30d = self._build_simulated_history(current_habits, projected_behavior, days=5, blend_max=0.9)
        risk_30d = risk_engine.calculate_risks(projected_log_30d, sim_recent_30d)

        return {
            'currentRisk': {
                'burnoutRisk': current_risk['burnoutRisk'],
                'dehydrationRisk': current_risk['dehydrationRisk'],
                'migraineRisk': current_risk['migraineRisk'],
                'anxietyRisk': current_risk['anxietyRisk'],
            },
            'projectedRisk7Days': {
                'burnoutRisk': risk_7d['burnoutRisk'],
                'dehydrationRisk': risk_7d['dehydrationRisk'],
                'migraineRisk': risk_7d['migraineRisk'],
                'anxietyRisk': risk_7d['anxietyRisk'],
                'recommendations': risk_7d['recommendations'],
            },
            'projectedRisk30Days': {
                'burnoutRisk': risk_30d['burnoutRisk'],
                'dehydrationRisk': risk_30d['dehydrationRisk'],
                'migraineRisk': risk_30d['migraineRisk'],
                'anxietyRisk': risk_30d['anxietyRisk'],
                'recommendations': risk_30d['recommendations'],
                'detectedPatterns': risk_30d['detectedPatterns'],
            },
            'analysis': self._generate_analysis(current_risk, risk_7d, risk_30d, projected_behavior),
        }

    def _blend_habits(self, current, projected, blend_factor=1.0):
        """Blend current habits toward projected behavior."""
        blended = {}
        numeric_keys = ['sleepHours', 'waterIntake', 'stressLevel', 'mood', 'steps', 'screenTime']

        for key in numeric_keys:
            curr_val = float(current.get(key, 0))
            proj_val = float(projected.get(key, curr_val))
            blended[key] = curr_val + (proj_val - curr_val) * blend_factor

        blended['missedMedication'] = projected.get('missedMedication', current.get('missedMedication', False))
        blended['symptoms'] = projected.get('symptoms', current.get('symptoms', []))

        return blended

    def _build_simulated_history(self, current, projected, days=3, blend_max=0.5):
        """Build a simulated history of gradual change."""
        history = []
        for i in range(days):
            factor = (i + 1) / days * blend_max
            history.append(self._blend_habits(current, projected, factor))
        return history

    def _generate_analysis(self, current, risk_7d, risk_30d, projected):
        """Generate a human-readable analysis of the simulation."""
        insights = []

        risk_keys = [
            ('burnoutRisk', 'Burnout'),
            ('dehydrationRisk', 'Dehydration'),
            ('migraineRisk', 'Migraine'),
            ('anxietyRisk', 'Anxiety'),
        ]

        for key, label in risk_keys:
            curr = current[key]
            proj_30 = risk_30d[key]
            diff = proj_30 - curr

            if diff > 20:
                insights.append(f'⚠️ {label} risk projected to increase significantly (+{diff} points) in 30 days with these habits.')
            elif diff > 10:
                insights.append(f'📈 {label} risk may increase moderately (+{diff} points) over 30 days.')
            elif diff < -20:
                insights.append(f'✅ {label} risk could decrease significantly ({diff} points) with these improvements!')
            elif diff < -10:
                insights.append(f'📉 {label} risk may decrease ({diff} points) over 30 days.')

        if not insights:
            insights.append('Your projected behavior maintains similar risk levels. Consider improvements for better outcomes.')

        return insights


# Singleton
risk_simulator = RiskSimulator()
