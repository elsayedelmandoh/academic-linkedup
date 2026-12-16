from django.test import TestCase

from accounts.models import StudentProfile, UniversityProfile, User
from matching.engine import (
    Candidate,
    build_candidate_vector,
    build_opportunity_vector,
    cosine_similarity,
    rank_candidates,
    score_candidate,
)
from matching.models import Match, Skill
from matching.services import rank_candidates_for, recommend_for_user
from opportunities.models import Opportunity


class CosineSimilarityTests(TestCase):
    def test_identical_vectors_score_one(self):
        vector = build_opportunity_vector(["Python", "Django"])
        self.assertAlmostEqual(cosine_similarity(vector, vector), 1.0)

    def test_disjoint_vectors_score_zero(self):
        a = build_opportunity_vector(["Python"])
        b = build_opportunity_vector(["Teaching"])
        self.assertEqual(cosine_similarity(a, b), 0.0)

    def test_empty_vector_scores_zero(self):
        self.assertEqual(cosine_similarity({}, build_opportunity_vector(["Python"])), 0.0)

    def test_interest_weights_below_skills(self):
        vector = build_candidate_vector(["Python"], ["Django"])
        self.assertEqual(vector["python"], 1.0)
        self.assertLess(vector["django"], 1.0)

    def test_partial_overlap_is_between_zero_and_one(self):
        candidate = build_candidate_vector(["Python", "SQL"], [])
        opportunity = build_opportunity_vector(["Python", "Django", "SQL"])
        score = cosine_similarity(candidate, opportunity)
        self.assertGreater(score, 0.0)
        self.assertLess(score, 1.0)

    def test_extra_skills_do_not_inflate_the_score(self):
        focused = build_candidate_vector(["Python", "SQL"], [])
        padded = build_candidate_vector(
            ["Python", "SQL", "Teaching", "English", "React", "Docker"], []
        )
        opportunity = build_opportunity_vector(["Python", "SQL"])
        self.assertGreater(cosine_similarity(focused, opportunity), cosine_similarity(padded, opportunity))


class ScoringTests(TestCase):
    def test_score_candidate_reports_matches_and_gaps(self):
        candidate = Candidate(key="c1", name="Test Candidate", skills=("Python", "SQL"), interests=("NLP",))
        result = score_candidate(candidate, ["Python", "SQL", "NLP", "Django"])
        self.assertEqual(set(result.matched_skills), {"Python", "SQL"})
        self.assertEqual(set(result.interest_hits), {"NLP"})
        self.assertEqual(set(result.missing_skills), {"Django"})
        self.assertIn("Shares 2 of 4 listed skills", result.explanation)

    def test_ranking_is_best_first(self):
        candidates = [
            Candidate(key="a", name="Weak", skills=("Python",)),
            Candidate(key="b", name="Strong", skills=("Python", "Django", "SQL")),
        ]
        ranked = rank_candidates(candidates, ["Python", "Django", "SQL"])
        self.assertEqual([result.candidate.name for result in ranked], ["Strong", "Weak"])

    def test_opportunity_without_skills_cannot_be_scored(self):
        candidate = Candidate(key="a", name="Anyone", skills=("Python",))
        result = score_candidate(candidate, [])
        self.assertEqual(result.score, 0.0)
        self.assertIn("no skills", result.explanation)


class ServiceTests(TestCase):
    def setUp(self):
        self.python = Skill.objects.create(name="Python", slug="python")
        self.django = Skill.objects.create(name="Django", slug="django")

        university_user = User.objects.create_user(
            email="uni@example.edu", password="pw12345678", full_name="Test University",
            role=User.Role.UNIVERSITY,
        )
        self.university = UniversityProfile.objects.create(user=university_user, name="Test University")

        self.opportunity = Opportunity.objects.create(
            university=self.university, title="Backend engineer", description="Django work",
        )
        self.opportunity.skills.set([self.python, self.django])

        student_user = User.objects.create_user(
            email="student@example.edu", password="pw12345678", full_name="Test Student",
            role=User.Role.STUDENT,
        )
        self.student = StudentProfile.objects.create(user=student_user, headline="Student")
        self.student.skills.set([self.python])

    def test_rank_candidates_for_persists_scores(self):
        rows = rank_candidates_for(self.opportunity)
        self.assertEqual(len(rows), 1)
        self.assertGreater(rows[0]["result"].score, 0.0)
        match = Match.objects.get(opportunity=self.opportunity, student=self.student)
        self.assertAlmostEqual(match.score, rows[0]["result"].score, places=5)

    def test_recommend_for_user_sorts_descending(self):
        second = Opportunity.objects.create(
            university=self.university, title="Python only", description="Scripting",
        )
        second.skills.set([self.python])
        rows = recommend_for_user(self.student.user)
        scores = [row["result"].score for row in rows]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(rows[0]["opportunity"], second)

    def test_recommend_for_university_account_is_empty(self):
        self.assertEqual(recommend_for_user(self.university.user), [])
