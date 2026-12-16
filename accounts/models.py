from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email, password, **extra):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("role", User.Role.STUDENT)
        return self._create(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("role", User.Role.ADMIN)
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self._create(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    """One account per person or institution; the role decides what it can do."""

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        TEACHER = "teacher", "Teacher"
        UNIVERSITY = "university", "University"
        ADMIN = "admin", "Admin"

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=120)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} <{self.email}>"

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_teacher(self):
        return self.role == self.Role.TEACHER

    @property
    def is_university(self):
        return self.role == self.Role.UNIVERSITY


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    headline = models.CharField(max_length=160, blank=True)
    bio = models.TextField(blank=True)
    city = models.CharField(max_length=80, blank=True)
    degree = models.CharField(max_length=120, blank=True)
    graduation_year = models.PositiveSmallIntegerField(null=True, blank=True)
    skills = models.ManyToManyField("matching.Skill", blank=True, related_name="students")
    interests = models.ManyToManyField(
        "matching.Skill", blank=True, related_name="interested_students"
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.full_name

    @property
    def skill_names(self):
        return sorted(skill.name for skill in self.skills.all())

    @property
    def interest_names(self):
        return sorted(skill.name for skill in self.interests.all())


class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="teacher_profile")
    headline = models.CharField(max_length=160, blank=True)
    bio = models.TextField(blank=True)
    city = models.CharField(max_length=80, blank=True)
    degree = models.CharField(max_length=120, blank=True)
    years_experience = models.PositiveSmallIntegerField(null=True, blank=True)
    subjects = models.ManyToManyField("matching.Skill", blank=True, related_name="teachers")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.full_name

    @property
    def subject_names(self):
        return sorted(skill.name for skill in self.subjects.all())


class UniversityProfile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="university_profile"
    )
    name = models.CharField(max_length=160)
    city = models.CharField(max_length=80, blank=True)
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
