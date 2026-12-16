from django.db import models


class Skill(models.Model):
    """Canonical skill or subject shared by profiles and opportunities."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Match(models.Model):
    """A stored cosine-similarity score between one opportunity and one candidate."""

    opportunity = models.ForeignKey(
        "opportunities.Opportunity", on_delete=models.CASCADE, related_name="matches"
    )
    student = models.ForeignKey(
        "accounts.StudentProfile",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="matches",
    )
    teacher = models.ForeignKey(
        "accounts.TeacherProfile",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="matches",
    )
    score = models.FloatField(help_text="Cosine similarity between the two vectors, in [0, 1].")
    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    interest_hits = models.JSONField(default=list, blank=True)
    explanation = models.TextField(blank=True)
    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-score"]
        constraints = [
            models.UniqueConstraint(
                fields=["opportunity", "student"], name="unique_match_per_student"
            ),
            models.UniqueConstraint(
                fields=["opportunity", "teacher"], name="unique_match_per_teacher"
            ),
        ]

    def __str__(self):
        return f"{self.candidate_label()} -> {self.opportunity.title}: {self.score:.3f}"

    @property
    def candidate(self):
        return self.student or self.teacher

    def candidate_label(self):
        candidate = self.candidate
        return candidate.user.full_name if candidate else "unknown"
