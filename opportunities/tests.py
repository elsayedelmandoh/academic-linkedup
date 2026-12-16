from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from accounts.models import StudentProfile, UniversityProfile, User
from matching.models import Skill
from opportunities.models import Application, Opportunity


class OpportunityApiTests(TestCase):
    def setUp(self):
        self.python = Skill.objects.create(name="Python", slug="python")
        self.sql = Skill.objects.create(name="SQL", slug="sql")

        self.university_user = User.objects.create_user(
            email="uni@example.edu", password="pw12345678", full_name="Test University",
            role=User.Role.UNIVERSITY,
        )
        self.university = UniversityProfile.objects.create(
            user=self.university_user, name="Test University"
        )
        self.student_user = User.objects.create_user(
            email="student@example.edu", password="pw12345678", full_name="Test Student",
            role=User.Role.STUDENT,
        )
        self.student = StudentProfile.objects.create(user=self.student_user)
        self.student.skills.set([self.python, self.sql])

        self.client = APIClient()

    def authenticate(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_anonymous_access_is_refused(self):
        response = self.client.get("/api/opportunities/")
        self.assertIn(response.status_code, (401, 403))

    def test_university_can_create_an_opportunity(self):
        self.authenticate(self.university_user)
        response = self.client.post(
            "/api/opportunities/",
            {
                "title": "Backend engineer",
                "description": "Django services",
                "kind": "full_time",
                "level": "any",
                "city": "Giza",
                "skills": ["python", "sql"],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        opportunity = Opportunity.objects.get(title="Backend engineer")
        self.assertEqual(opportunity.university, self.university)
        self.assertEqual(set(opportunity.skill_names), {"Python", "SQL"})

    def test_student_cannot_create_an_opportunity(self):
        self.authenticate(self.student_user)
        response = self.client.post(
            "/api/opportunities/",
            {"title": "Nope", "description": "x", "skills": ["python"]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Opportunity.objects.exists())

    def test_owner_reads_ranked_candidates(self):
        opportunity = Opportunity.objects.create(
            university=self.university, title="Backend engineer", description="Django services"
        )
        opportunity.skills.set([self.python, self.sql])
        self.authenticate(self.university_user)
        response = self.client.get(f"/api/opportunities/{opportunity.pk}/candidates/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        candidate = payload["candidates"][0]
        self.assertAlmostEqual(candidate["score"], 1.0, places=4)
        self.assertIn("Shares 2 of 2 listed skills", candidate["explanation"])

    def test_other_university_cannot_read_candidates(self):
        opportunity = Opportunity.objects.create(
            university=self.university, title="Backend engineer", description="Django services"
        )
        other = User.objects.create_user(
            email="other@example.edu", password="pw12345678", full_name="Other University",
            role=User.Role.UNIVERSITY,
        )
        UniversityProfile.objects.create(user=other, name="Other University")
        self.authenticate(other)
        response = self.client.get(f"/api/opportunities/{opportunity.pk}/candidates/")
        self.assertEqual(response.status_code, 403)

    def test_recommendations_are_sorted_and_explained(self):
        low = Opportunity.objects.create(
            university=self.university, title="Python only", description="Scripting"
        )
        low.skills.set([self.python])
        high = Opportunity.objects.create(
            university=self.university, title="Python and SQL", description="Data work"
        )
        high.skills.set([self.python, self.sql])
        self.authenticate(self.student_user)
        response = self.client.get("/api/recommendations/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 2)
        self.assertEqual(payload["recommendations"][0]["title"], "Python and SQL")
        self.assertGreater(
            payload["recommendations"][0]["score"],
            payload["recommendations"][1]["score"],
        )
        self.assertIn("Shares", payload["recommendations"][0]["explanation"])

    def test_student_can_apply_once(self):
        opportunity = Opportunity.objects.create(
            university=self.university, title="Backend engineer", description="Django services"
        )
        self.authenticate(self.student_user)
        payload = {"opportunity": opportunity.pk, "note": "Interested."}
        first = self.client.post("/api/applications/", payload, format="json")
        second = self.client.post("/api/applications/", payload, format="json")
        self.assertEqual(first.status_code, 201, first.content)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(Application.objects.count(), 1)
