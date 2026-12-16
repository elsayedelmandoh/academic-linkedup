"""Server-rendered opportunity pages."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views.generic import CreateView, DetailView, ListView

from matching.services import rank_candidates_for

from .forms import OpportunityForm
from .models import Opportunity


class OpportunityListView(LoginRequiredMixin, ListView):
    template_name = "opportunities/list.html"
    context_object_name = "opportunities"
    paginate_by = 20

    def get_queryset(self):
        return Opportunity.objects.filter(is_active=True).select_related(
            "university"
        ).prefetch_related("skills")


class OpportunityCreateView(LoginRequiredMixin, CreateView):
    model = Opportunity
    form_class = OpportunityForm
    template_name = "opportunities/form.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not request.user.is_university:
            messages.info(request, "Only university accounts can post an opportunity.")
            return redirect("dashboard")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        university = self.request.user.university_profile
        form.instance.university = university
        response = super().form_valid(form)
        rank_candidates_for(self.object)
        messages.success(self.request, "Opportunity published and candidates ranked.")
        return response


class OpportunityDetailView(LoginRequiredMixin, DetailView):
    model = Opportunity
    template_name = "opportunities/detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        opportunity = self.object
        context["is_owner"] = opportunity.university.user_id == self.request.user.id
        if context["is_owner"]:
            context["rows"] = rank_candidates_for(opportunity)
            context["applications"] = opportunity.applications.select_related("applicant")
        elif self.request.user.role in ("student", "teacher"):
            from matching.services import recommend_for_user

            for row in recommend_for_user(self.request.user):
                if row["opportunity"].pk == opportunity.pk:
                    context["my_match"] = row["result"]
                    break
        return context
