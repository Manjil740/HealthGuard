from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserProfileViewSet, MedicalRecordViewSet, PrescriptionViewSet,
    MedicineReminderViewSet, AppointmentViewSet, HealthMetricViewSet,
    DietPlanViewSet, AIConsultationViewSet, EmergencyContactViewSet,
    DietPlanViewSet, AIConsultationViewSet, EmergencyContactViewSet,
    DoctorReviewViewSet, dashboard_stats, health_education,
    UserRegistrationView
)
from .risk_views import (
    DailyLogViewSet, RiskAssessmentViewSet, HealthInsightViewSet,
    simulate_risk
)

router = DefaultRouter()
router.register(r'profiles', UserProfileViewSet, basename='profile')
router.register(r'medical-records', MedicalRecordViewSet, basename='medical-record')
router.register(r'prescriptions', PrescriptionViewSet, basename='prescription')
router.register(r'medicine-reminders', MedicineReminderViewSet, basename='medicine-reminder')
router.register(r'appointments', AppointmentViewSet, basename='appointment')
router.register(r'health-metrics', HealthMetricViewSet, basename='health-metric')
router.register(r'diet-plans', DietPlanViewSet, basename='diet-plan')
router.register(r'ai-consultations', AIConsultationViewSet, basename='ai-consultation')
router.register(r'emergency-contacts', EmergencyContactViewSet, basename='emergency-contact')
router.register(r'doctor-reviews', DoctorReviewViewSet, basename='doctor-review')
router.register(r'daily-log', DailyLogViewSet, basename='daily-log')
router.register(r'risk-assessment', RiskAssessmentViewSet, basename='risk-assessment')
router.register(r'health-insights', HealthInsightViewSet, basename='health-insight')
router.register(r'auth/register', UserRegistrationView, basename='register')

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/stats/', dashboard_stats, name='dashboard-stats'),
    path('health-education/', health_education, name='health-education'),
    path('simulate-risk/', simulate_risk, name='simulate-risk'),
    path('auth/', include('rest_framework.urls')),
]