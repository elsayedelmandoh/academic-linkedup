from django.conf import settings
from django.db import models
from django.urls import reverse


class Opportunity(models.Model):
    """An academic opening posted by a university."""

    class Kind(models.TextChoices):
        TEACHING = "teaching", "Teaching position"
        RESEARCH = "research", "Research position"
        INTERNSHIP = "internship", "Internship"
        SCHOLARSHIP = "scholarship", "Scholarship"
        FULL_TIME = "full_time", "Full-time role"

    class Level(models.TextChoices):
        UNDERGRADUATE = "undergraduate", "Undergraduate"
        GRADUATE = "graduate", "Graduate"
        ANY = "any", "Any level"

    university = models.ForeignKey(
        "accounts.UniversityProfile", on_delete=models.CASCADE, related_name="opportunities"
    )
    title = models.CharField(max_length=160)
    description = models.TextField()
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.TEACHING)
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.ANY)
    city = models.CharField(max_length=80, blank=True)
    skills = models.ManyToManyField("matching.Skill", blank=True, related_name="opportunities")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("opportunity-detail", args=[self.pk])

    @property
    def skill_names(self):
        return sorted(skill.name for skill in self.skills.all())


class Application(models.Model):
    """A candidate's application to one opportunity."""

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        SHORTLISTED = "shortlisted", "Shortlisted"
        REJECTED = "rejected", "Rejected"

    opportunity = models.ForeignKey(
        Opportunity, on_delete=models.CASCADE, related_name="applications"
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications"
    )
    note = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["opportunity", "applicant"], name="one_application_per_candidate"
            )
        ]

    def __str__(self):
        return f"{self.applicant.full_name} -> {self.opportunity.title}"
