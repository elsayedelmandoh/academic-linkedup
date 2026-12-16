"""Server-rendered account pages: dashboard and profile editing."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import TemplateView, UpdateView

from matching.models import Skill
from matching.services import recommend_for_user

from .forms import StudentProfileForm, TeacherProfileForm
from .models import StudentProfile, TeacherProfile, UniversityProfile, User


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["role"] = user.role

        if user.role == User.Role.UNIVERSITY:
            university = UniversityProfile.objects.filter(user=user).first()
            opportunities = (
                university.opportunities.prefetch_related("skills").order_by("-created_at")
                if university
                else []
            )
            context["university"] = university
            context["opportunities"] = opportunities
            context["candidate_count"] = (
                StudentProfile.objects.count() + TeacherProfile.objects.count()
            )
            context["skill_count"] = Skill.objects.count()
        elif user.role in (User.Role.STUDENT, User.Role.TEACHER):
            rows = recommend_for_user(user)
            context["matches"] = rows[:4]
            context["profile"] = getattr(user, "student_profile", None) or getattr(
                user, "teacher_profile", None
            )
        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "accounts/profile.html"

    def get_object(self, queryset=None):
        if self.request.user.role == User.Role.TEACHER:
            return TeacherProfile.objects.get(user=self.request.user)
        return StudentProfile.objects.get(user=self.request.user)

    def get_form_class(self):
        if self.request.user.role == User.Role.TEACHER:
            return TeacherProfileForm
        return StudentProfileForm

    def form_valid(self, form):
        messages.success(self.request, "Profile saved. Your matches were recalculated.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("profile")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.role == User.Role.UNIVERSITY:
            messages.info(request, "University accounts post opportunities; candidate profiles are read-only.")
            return redirect("dashboard")
        return super().dispatch(request, *args, **kwargs)
