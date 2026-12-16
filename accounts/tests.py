from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import StudentProfile, User


class RegistrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_returns_token_and_profile_role(self):
        response = self.client.post(
            "/api/auth/register/",
            {"email": "New.Student@Example.edu", "full_name": "New Student",
             "password": "pw12345678", "role": "student"},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        payload = response.json()
        self.assertTrue(payload["token"])
        user = User.objects.get(email="new.student@example.edu")
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(StudentProfile.objects.filter(user=user).exists())

    def test_university_registration_requires_an_institution_name(self):
        response = self.client.post(
            "/api/auth/register/",
            {"email": "uni@example.edu", "full_name": "Some University",
             "password": "pw12345678", "role": "university"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_duplicate_email_is_refused(self):
        User.objects.create_user(email="a@example.edu", password="pw12345678", full_name="A")
        response = self.client.post(
            "/api/auth/register/",
            {"email": "a@example.edu", "full_name": "A", "password": "pw12345678", "role": "student"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class ProfilePermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            email="owner@example.edu", password="pw12345678", full_name="Owner",
            role=User.Role.STUDENT,
        )
        self.other = User.objects.create_user(
            email="other@example.edu", password="pw12345678", full_name="Other",
            role=User.Role.STUDENT,
        )
        self.profile = StudentProfile.objects.create(user=self.owner, headline="Owner profile")
        StudentProfile.objects.create(user=self.other, headline="Other profile")

    def test_owner_can_update_own_profile(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/students/{self.profile.pk}/", {"headline": "Updated"}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.headline, "Updated")

    def test_other_user_cannot_update_someone_elses_profile(self):
        self.client.force_authenticate(self.other)
        response = self.client.patch(
            f"/api/students/{self.profile.pk}/", {"headline": "Hijacked"}, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.headline, "Owner profile")


class PageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="page@example.edu", password="pw12345678", full_name="Page User",
            role=User.Role.STUDENT,
        )
        StudentProfile.objects.create(user=self.user, headline="Page profile")

    def test_dashboard_requires_login(self):
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_dashboard_renders_for_a_student(self):
        self.client.force_login(self.user)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Top matches for you")

    def test_recommendations_page_renders(self):
        self.client.force_login(self.user)
        response = self.client.get("/recommendations/")
        self.assertEqual(response.status_code, 200)

    def test_login_page_renders(self):
        response = self.client.get("/accounts/login/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sign in")
