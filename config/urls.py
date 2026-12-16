"""URL configuration: server-rendered pages plus the REST API."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from accounts import api as accounts_api
from accounts import views as accounts_views
from matching import views as matching_views
from opportunities import api as opportunities_api
from opportunities import views as opportunities_views

router = DefaultRouter()
# The api- prefix on each basename keeps the generated URL names from colliding
# with the server-rendered page routes below (for example "opportunity-detail").
router.register("students", accounts_api.StudentProfileViewSet, basename="api-student")
router.register("teachers", accounts_api.TeacherProfileViewSet, basename="api-teacher")
router.register("universities", accounts_api.UniversityProfileViewSet, basename="api-university")
router.register("opportunities", opportunities_api.OpportunityViewSet, basename="api-opportunity")
router.register("applications", opportunities_api.ApplicationViewSet, basename="api-application")

urlpatterns = [
    path("admin/", admin.site.urls),

    # Server-rendered interface
    path("", accounts_views.DashboardView.as_view(), name="dashboard"),
    path("dashboard/", accounts_views.DashboardView.as_view(), name="dashboard"),
    path("profile/", accounts_views.ProfileUpdateView.as_view(), name="profile"),
    path("opportunities/", opportunities_views.OpportunityListView.as_view(), name="opportunity-list"),
    path("opportunities/new/", opportunities_views.OpportunityCreateView.as_view(), name="opportunity-create"),
    path("opportunities/<int:pk>/", opportunities_views.OpportunityDetailView.as_view(), name="opportunity-detail"),
    path("recommendations/", matching_views.RecommendationsView.as_view(), name="recommendations"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),

    # REST API
    path("api/", include(router.urls)),
    path("api/auth/token/", obtain_auth_token, name="api-token"),
    path("api/auth/register/", accounts_api.RegisterView.as_view(), name="api-register"),
    path("api/auth/me/", accounts_api.MeView.as_view(), name="api-me"),
    path("api/recommendations/", matching_views.RecommendationListAPI.as_view(), name="api-recommendations"),
    path("api/skills/", opportunities_api.SkillListView.as_view(), name="api-skills"),
]
