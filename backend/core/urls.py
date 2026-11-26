from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

urlpatterns = [
    # auth
    path("auth/register/", views.RegisterView.as_view()),
    path("auth/login/", TokenObtainPairView.as_view()),
    path("auth/refresh/", TokenRefreshView.as_view()),
    path("auth/me/", views.MeView.as_view()),
    # profile & skills
    path("profile/", views.ProfileView.as_view()),
    path("profile/skills/", views.StudentSkillCreateView.as_view()),
    path("profile/skills/<int:pk>/", views.StudentSkillDetailView.as_view()),
    path("skills/", views.SkillListView.as_view()),
    path("resume/", views.ResumeUploadView.as_view()),
    # jobs & analysis
    path("jobs/", views.JobListView.as_view()),
    path("jobs/recommended/", views.RecommendedJobsView.as_view()),
    path("jobs/<int:pk>/", views.JobDetailView.as_view()),
    path("jobs/<int:pk>/analyze/", views.AnalyzeJobView.as_view()),
    path("reports/", views.ReportListView.as_view()),
    # learning
    path("resources/", views.ResourceListView.as_view()),
    path("progress/", views.ProgressView.as_view()),
    # live jobs, free courses, AI coach
    path("live-jobs/", views.LiveJobsView.as_view()),
    path("courses/", views.CourseSearchView.as_view()),
    path("coach/", views.CoachView.as_view()),
    # dashboard
    path("dashboard/", views.DashboardView.as_view()),
]
