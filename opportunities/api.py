"""Opportunity, application and skill endpoints."""
from rest_framework import generics, permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.api import skill_field
from matching.models import Skill
from matching.services import rank_candidates_for

from .models import Application, Opportunity


class OpportunitySerializer(serializers.ModelSerializer):
    university_name = serializers.CharField(source="university.name", read_only=True)
    skills = skill_field()
    match_count = serializers.IntegerField(source="matches.count", read_only=True)

    class Meta:
        model = Opportunity
        fields = [
            "id", "university", "university_name", "title", "description", "kind",
            "level", "city", "skills", "is_active", "created_at", "match_count",
        ]
        read_only_fields = ["id", "university", "university_name", "created_at", "match_count"]


class ApplicationSerializer(serializers.ModelSerializer):
    applicant_name = serializers.CharField(source="applicant.full_name", read_only=True)
    opportunity_title = serializers.CharField(source="opportunity.title", read_only=True)

    class Meta:
        model = Application
        fields = [
            "id", "opportunity", "opportunity_title", "applicant", "applicant_name",
            "note", "status", "created_at",
        ]
        read_only_fields = ["id", "applicant", "applicant_name", "opportunity_title", "created_at"]

    def validate(self, attrs):
        request = self.context.get("request")
        if request and Application.objects.filter(
            opportunity=attrs["opportunity"], applicant=request.user
        ).exists():
            raise serializers.ValidationError("This candidate has already applied to that opportunity.")
        return attrs


class IsUniversityOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.university.user_id == request.user.id


class OpportunityViewSet(viewsets.ModelViewSet):
    serializer_class = OpportunitySerializer
    permission_classes = [permissions.IsAuthenticated, IsUniversityOwnerOrReadOnly]

    def get_queryset(self):
        queryset = Opportunity.objects.select_related("university").prefetch_related("skills")
        kind = self.request.query_params.get("kind")
        city = self.request.query_params.get("city")
        skill = self.request.query_params.get("skill")
        if kind:
            queryset = queryset.filter(kind=kind)
        if city:
            queryset = queryset.filter(city__icontains=city)
        if skill:
            queryset = queryset.filter(skills__slug=skill).distinct()
        return queryset

    def perform_create(self, serializer):
        university = getattr(self.request.user, "university_profile", None)
        if university is None:
            raise serializers.ValidationError(
                {"detail": "Only university accounts can post opportunities."}
            )
        serializer.save(university=university)

    @action(detail=True, methods=["get"])
    def candidates(self, request, pk=None):
        """Ranked candidates for this opportunity, with the score breakdown."""
        opportunity = self.get_object()
        if opportunity.university.user_id != request.user.id and not request.user.is_staff:
            return Response({"detail": "Only the posting university can read its candidates."}, status=403)
        rows = rank_candidates_for(opportunity)
        payload = [
            {
                "candidate": row["result"].candidate.name,
                "kind": "student" if row["profile"].__class__.__name__ == "StudentProfile" else "teacher",
                "score": round(row["result"].score, 4),
                "score_percent": row["result"].score_percent,
                "matched_skills": list(row["result"].matched_skills),
                "missing_skills": list(row["result"].missing_skills),
                "interest_hits": list(row["result"].interest_hits),
                "explanation": row["result"].explanation,
            }
            for row in rows
        ]
        return Response({"opportunity": opportunity.title, "count": len(payload), "candidates": payload})


class ApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = ApplicationSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = Application.objects.select_related("applicant", "opportunity")
        if user.is_staff:
            return queryset
        if user.is_university:
            return queryset.filter(opportunity__university__user=user)
        return queryset.filter(applicant=user)

    def perform_create(self, serializer):
        serializer.save(applicant=self.request.user)


class SkillListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return Response([{"name": skill.name, "slug": skill.slug} for skill in Skill.objects.all()])
