"""Server-rendered recommendations page and its JSON twin."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import recommend_for_user


class RecommendationsView(LoginRequiredMixin, TemplateView):
    template_name = "matching/recommendations.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rows = recommend_for_user(self.request.user)
        context["rows"] = rows
        context["profile"] = getattr(self.request.user, "student_profile", None) or getattr(
            self.request.user, "teacher_profile", None
        )
        return context


class RecommendationListAPI(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        rows = recommend_for_user(request.user)
        return Response(
            {
                "count": len(rows),
                "recommendations": [
                    {
                        "opportunity_id": row["opportunity"].pk,
                        "title": row["opportunity"].title,
                        "university": row["opportunity"].university.name,
                        "score": round(row["result"].score, 4),
                        "score_percent": row["result"].score_percent,
                        "matched_skills": list(row["result"].matched_skills),
                        "missing_skills": list(row["result"].missing_skills),
                        "interest_hits": list(row["result"].interest_hits),
                        "explanation": row["result"].explanation,
                    }
                    for row in rows
                ],
            }
        )
