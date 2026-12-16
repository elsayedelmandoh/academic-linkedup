"""Load a small, deterministic demo dataset so the platform runs immediately.

The dataset is fictional: three universities, five students, two teachers and
six openings. It exists so a fresh checkout shows ranked matches on the first
page load instead of an empty database.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from accounts.models import StudentProfile, TeacherProfile, UniversityProfile, User
from matching.models import Skill
from matching.services import rank_candidates_for
from opportunities.models import Application, Opportunity

PASSWORD = "demo12345"

SKILLS = [
    "Python", "Django", "REST APIs", "SQL", "Machine Learning", "NLP",
    "Computer Vision", "Data Analysis", "JavaScript", "React", "Docker",
    "Statistics", "Deep Learning", "Teaching", "Curriculum Design",
    "Research Methods", "Academic Writing", "English", "Arabic", "Linux",
]

UNIVERSITIES = [
    ("Nile Valley University", "Giza", "https://nilevalley.example.edu",
     "Public research university with a faculty of artificial intelligence.", "hiring@nilevalley.example.edu"),
    ("Delta Institute of Technology", "Mansoura", "https://delta-tech.example.edu",
     "Engineering and computing institute on the Nile delta.", "talent@delta-tech.example.edu"),
    ("Red Sea University", "Hurghada", "https://redsea-univ.example.edu",
     "Coastal university with applied research labs.", "jobs@redsea-univ.example.edu"),
]

STUDENTS = [
    ("nour.hassan@example.edu", "Nour Hassan", "MSc student in data science", "Cairo",
     "MSc Data Science", 2027,
     ["Python", "Django", "REST APIs", "SQL", "Machine Learning", "NLP"],
     ["Deep Learning", "Research Methods"],
     "Builds retrieval and ranking services; looking for a research assistantship."),
    ("youssef.adel@example.edu", "Youssef Adel", "Final-year computer science student", "Giza",
     "BSc Computer Science", 2026,
     ["JavaScript", "React", "Python", "SQL"],
     ["Machine Learning"],
     "Front-end developer moving toward full-stack product work."),
    ("salma.fathy@example.edu", "Salma Fathy", "Information systems graduate", "Mansoura",
     "BSc Information Systems", 2025,
     ["SQL", "Data Analysis", "Statistics", "Python"],
     ["Teaching"],
     "Analyst interested in institutional research and teaching support."),
    ("karim.mostafa@example.edu", "Karim Mostafa", "MSc student in computer vision", "Alexandria",
     "MSc Artificial Intelligence", 2027,
     ["Python", "Deep Learning", "Computer Vision", "Machine Learning", "Docker"],
     ["NLP"],
     "Trains vision models on small datasets and ships them in containers."),
    ("hana.ibrahim@example.edu", "Hana Ibrahim", "English and academic writing tutor", "Hurghada",
     "BSc Computer Science", 2024,
     ["Python", "Teaching", "Curriculum Design", "English"],
     ["Academic Writing"],
     "Runs writing workshops for first-year students."),
]

TEACHERS = [
    ("mona.kamel@example.edu", "Mona Kamel", "Associate professor, machine learning", "Giza",
     "PhD Computer Science", 9,
     ["Machine Learning", "Deep Learning", "Research Methods", "Academic Writing", "Python"]),
    ("tarek.sami@example.edu", "Tarek Sami", "Lecturer, data and statistics", "Mansoura",
     "MSc Statistics", 6,
     ["SQL", "Data Analysis", "Statistics", "Python"]),
]

OPPORTUNITIES = [
    ("Nile Valley University", "Assistant lecturer, machine learning", "teaching", "graduate", "Giza",
     "Teach two tutorial groups per term and support the machine learning lab. The role suits a "
     "graduate student who can explain models clearly and grade with a rubric.",
     ["Python", "Machine Learning", "Deep Learning", "Teaching"]),
    ("Nile Valley University", "Research assistant, Arabic NLP", "research", "graduate", "Giza",
     "Join a two-year project on Arabic text understanding: data preparation, evaluation harnesses "
     "and reproducible experiments. Publishing is encouraged.",
     ["Python", "NLP", "Machine Learning", "Research Methods"]),
    ("Delta Institute of Technology", "Full-stack developer, student platform", "full_time", "undergraduate", "Mansoura",
     "Extend the institute's student services platform: Django services, a REST API and a React "
     "front end used by 12,000 students each term.",
     ["Python", "Django", "REST APIs", "JavaScript", "React", "SQL"]),
    ("Delta Institute of Technology", "Data analyst, institutional research", "full_time", "any", "Mansoura",
     "Turn enrolment and outcomes data into reports the council can act on. Strong SQL and a "
     "statistical habit matter more than dashboards.",
     ["SQL", "Data Analysis", "Statistics", "Python"]),
    ("Red Sea University", "Teaching assistant, computer vision lab", "teaching", "graduate", "Hurghada",
     "Support the computer vision lab: prepare datasets, maintain training containers and help "
     "students debug their experiments.",
     ["Python", "Computer Vision", "Deep Learning", "Docker"]),
    ("Red Sea University", "Academic writing tutor", "teaching", "undergraduate", "Hurghada",
     "Run weekly writing clinics for first- and second-year students and review thesis drafts in "
     "the faculty's writing centre.",
     ["Academic Writing", "English", "Teaching"]),
]


class Command(BaseCommand):
    help = "Create the demo skills, universities, candidates and openings."

    @transaction.atomic
    def handle(self, *args, **options):
        skills = {}
        for name in SKILLS:
            skill, _ = Skill.objects.get_or_create(
                slug=slugify(name), defaults={"name": name}
            )
            skills[name] = skill

        universities = {}
        for name, city, website, description, email in UNIVERSITIES:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"full_name": name, "role": User.Role.UNIVERSITY},
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            profile, _ = UniversityProfile.objects.update_or_create(
                user=user,
                defaults={"name": name, "city": city, "website": website, "description": description},
            )
            universities[name] = profile

        for email, full_name, headline, city, degree, year, skill_names, interest_names, bio in STUDENTS:
            user, created = User.objects.get_or_create(
                email=email, defaults={"full_name": full_name, "role": User.Role.STUDENT}
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            profile, _ = StudentProfile.objects.update_or_create(
                user=user,
                defaults={
                    "headline": headline, "city": city, "degree": degree,
                    "graduation_year": year, "bio": bio,
                },
            )
            profile.skills.set([skills[name] for name in skill_names])
            profile.interests.set([skills[name] for name in interest_names])

        for email, full_name, headline, city, degree, years, subject_names in TEACHERS:
            user, created = User.objects.get_or_create(
                email=email, defaults={"full_name": full_name, "role": User.Role.TEACHER}
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            profile, _ = TeacherProfile.objects.update_or_create(
                user=user,
                defaults={
                    "headline": headline, "city": city, "degree": degree,
                    "years_experience": years,
                },
            )
            profile.subjects.set([skills[name] for name in subject_names])

        for university_name, title, kind, level, city, description, skill_names in OPPORTUNITIES:
            opportunity, _ = Opportunity.objects.update_or_create(
                university=universities[university_name],
                title=title,
                defaults={
                    "kind": kind, "level": level, "city": city,
                    "description": description, "is_active": True,
                },
            )
            opportunity.skills.set([skills[name] for name in skill_names])
            rank_candidates_for(opportunity)

        nour = User.objects.get(email="nour.hassan@example.edu")
        first = Opportunity.objects.get(title="Research assistant, Arabic NLP")
        Application.objects.get_or_create(
            opportunity=first, applicant=nour,
            defaults={"note": "Two years of retrieval work in Python; happy to share the repositories."},
        )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Skill.objects.count()} skills, {StudentProfile.objects.count()} students, "
            f"{TeacherProfile.objects.count()} teachers, {UniversityProfile.objects.count()} universities, "
            f"{Opportunity.objects.count()} opportunities, {Application.objects.count()} applications."
        ))
        self.stdout.write(
            f"University login: hiring@nilevalley.example.edu / {PASSWORD}\n"
            f"Student login:    nour.hassan@example.edu / {PASSWORD}"
        )
