"""Database-facing layer around the pure matching engine."""
from __future__ import annotations

from accounts.models import StudentProfile, TeacherProfile
from opportunities.models import Opportunity

from .engine import Candidate, MatchResult, rank_candidates, score_candidate
from .models import Match


def student_candidate(profile: StudentProfile) -> Candidate:
    return Candidate(
        key=f"student:{profile.pk}",
        name=profile.user.full_name,
        skills=tuple(profile.skill_names),
        interests=tuple(profile.interest_names),
    )


def teacher_candidate(profile: TeacherProfile) -> Candidate:
    return Candidate(
        key=f"teacher:{profile.pk}",
        name=profile.user.full_name,
        skills=tuple(profile.subject_names),
    )


def _store(opportunity: Opportunity, profile, result: MatchResult) -> None:
    defaults = {
        "score": round(result.score, 6),
        "matched_skills": list(result.matched_skills),
        "missing_skills": list(result.missing_skills),
        "interest_hits": list(result.interest_hits),
        "explanation": result.explanation,
    }
    if isinstance(profile, StudentProfile):
        Match.objects.update_or_create(
            opportunity=opportunity, student=profile, defaults=defaults
        )
    else:
        Match.objects.update_or_create(
            opportunity=opportunity, teacher=profile, defaults=defaults
        )


def rank_candidates_for(opportunity: Opportunity, persist: bool = True):
    """Rank every student and teacher against one opportunity."""
    skill_names = [skill.name for skill in opportunity.skills.all()]
    pairs = []
    for profile in StudentProfile.objects.select_related("user").prefetch_related(
        "skills", "interests"
    ):
        pairs.append((profile, student_candidate(profile)))
    for profile in TeacherProfile.objects.select_related("user").prefetch_related("subjects"):
        pairs.append((profile, teacher_candidate(profile)))

    results = rank_candidates([candidate for _, candidate in pairs], skill_names)
    profile_by_key = {candidate.key: profile for profile, candidate in pairs}

    rows = []
    for result in results:
        profile = profile_by_key[result.candidate.key]
        if persist:
            _store(opportunity, profile, result)
        rows.append({"profile": profile, "result": result})
    return rows


def recommend_for_user(user, persist: bool = True):
    """Rank every active opportunity against the signed-in candidate."""
    profile = getattr(user, "student_profile", None) or getattr(
        user, "teacher_profile", None
    )
    if profile is None:
        return []

    if isinstance(profile, StudentProfile):
        candidate = student_candidate(profile)
    else:
        candidate = teacher_candidate(profile)

    rows = []
    for opportunity in Opportunity.objects.filter(is_active=True).prefetch_related("skills"):
        result = score_candidate(candidate, [skill.name for skill in opportunity.skills.all()])
        if persist:
            _store(opportunity, profile, result)
        rows.append({"opportunity": opportunity, "result": result})

    rows.sort(key=lambda row: (-row["result"].score, row["opportunity"].title))
    return rows
