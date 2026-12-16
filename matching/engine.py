"""Cosine-similarity matching over skill and interest vectors.

A candidate is represented as a sparse vector over skill names: a listed skill
contributes weight 1.0, an interest contributes a smaller weight (0.6 by
default) because interest signals intent but not demonstrated ability. An
opportunity is a vector of its required skills, each weighted 1.0.

The score is the cosine of the angle between the two vectors, which is
scale-free: a profile with twelve skills and one with four are compared on
direction, not on size. Because both vectors are non-negative, the score lands
in [0, 1] and reads naturally as "how much of what this opportunity asks for
does this profile point at".
"""
from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

SKILL_WEIGHT = 1.0
INTEREST_WEIGHT = 0.6


@dataclass(frozen=True)
class Candidate:
    """One rankable person, decoupled from the database layer."""

    key: str
    name: str
    skills: tuple[str, ...]
    interests: tuple[str, ...] = ()


@dataclass(frozen=True)
class MatchResult:
    candidate: Candidate
    score: float
    matched_skills: tuple[str, ...]
    missing_skills: tuple[str, ...]
    interest_hits: tuple[str, ...]
    explanation: str

    @property
    def score_percent(self) -> float:
        return round(self.score * 100, 1)


def _normalize(names) -> set[str]:
    return {name.strip().lower() for name in names if name and name.strip()}


def build_candidate_vector(skills, interests=(), interest_weight: float = INTEREST_WEIGHT):
    """Sparse vector for a candidate: skills at full weight, interests below them."""
    vector: dict[str, float] = {}
    for name in _normalize(skills):
        vector[name] = SKILL_WEIGHT
    for name in _normalize(interests):
        vector.setdefault(name, interest_weight)
    return vector


def build_opportunity_vector(skills):
    """Sparse vector for an opportunity: every listed skill at full weight."""
    return {name: SKILL_WEIGHT for name in _normalize(skills)}


def cosine_similarity(a: dict[str, float], b: dict[str, float]) -> float:
    """Cosine of the angle between two sparse non-negative vectors."""
    if not a or not b:
        return 0.0
    shared = set(a) & set(b)
    dot = sum(a[name] * b[name] for name in shared)
    norm_a = sqrt(sum(value * value for value in a.values()))
    norm_b = sqrt(sum(value * value for value in b.values()))
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


def build_explanation(matched, missing, interest_hits, total, score) -> str:
    if not total:
        return "This opportunity lists no skills yet, so it cannot be scored."
    sentence = f"Shares {len(matched)} of {total} listed skills"
    if matched:
        sentence += " (" + ", ".join(matched) + ")"
    sentence += "."
    if interest_hits:
        sentence += " Interest overlap: " + ", ".join(interest_hits) + "."
    if missing:
        sentence += " Not on the profile: " + ", ".join(missing) + "."
    return sentence


def score_candidate(candidate: Candidate, opportunity_skills) -> MatchResult:
    """Score one candidate against one opportunity and explain the number."""
    display = {}
    for name in opportunity_skills:
        if name and name.strip():
            display.setdefault(name.strip().lower(), name.strip())

    candidate_vector = build_candidate_vector(candidate.skills, candidate.interests)
    opportunity_vector = build_opportunity_vector(opportunity_skills)
    score = cosine_similarity(candidate_vector, opportunity_vector)

    candidate_skills = _normalize(candidate.skills)
    candidate_interests = _normalize(candidate.interests)

    matched = tuple(display[key] for key in display if key in candidate_skills)
    interest_hits = tuple(
        display[key]
        for key in display
        if key in candidate_interests and key not in candidate_skills
    )
    missing = tuple(
        display[key]
        for key in display
        if key not in candidate_skills and key not in candidate_interests
    )

    return MatchResult(
        candidate=candidate,
        score=score,
        matched_skills=matched,
        missing_skills=missing,
        interest_hits=interest_hits,
        explanation=build_explanation(matched, missing, interest_hits, len(display), score),
    )


def rank_candidates(candidates, opportunity_skills) -> list[MatchResult]:
    """Score every candidate and return them best first."""
    results = [score_candidate(candidate, opportunity_skills) for candidate in candidates]
    results.sort(key=lambda result: (-result.score, result.candidate.name))
    return results
