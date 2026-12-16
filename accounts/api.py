"""Authentication, registration and profile endpoints."""
from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, serializers, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.response import Response

from matching.models import Skill

from .models import StudentProfile, TeacherProfile, UniversityProfile

User = get_user_model()


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Anyone signed in may read; only the owner may write."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user_id == request.user.id


def skill_field():
    """A list of skill slugs, written and read as slugs."""
    return serializers.SlugRelatedField(
        slug_field="slug", many=True, queryset=Skill.objects.all()
    )


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role"]
        read_only_fields = fields


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)
    skills = skill_field()
    interests = skill_field()

    class Meta:
        model = StudentProfile
        fields = [
            "id", "user", "headline", "bio", "city", "degree", "graduation_year",
            "skills", "interests", "updated_at",
        ]
        read_only_fields = ["id", "user", "updated_at"]


class TeacherProfileSerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)
    subjects = skill_field()

    class Meta:
        model = TeacherProfile
        fields = [
            "id", "user", "headline", "bio", "city", "degree", "years_experience",
            "subjects", "updated_at",
        ]
        read_only_fields = ["id", "user", "updated_at"]


class UniversityProfileSerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)

    class Meta:
        model = UniversityProfile
        fields = ["id", "user", "name", "city", "website", "description", "updated_at"]
        read_only_fields = ["id", "user", "updated_at"]


class StudentProfileViewSet(viewsets.ModelViewSet):
    serializer_class = StudentProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        return StudentProfile.objects.select_related("user").prefetch_related("skills", "interests")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TeacherProfileViewSet(viewsets.ModelViewSet):
    serializer_class = TeacherProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        return TeacherProfile.objects.select_related("user").prefetch_related("subjects")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class UniversityProfileViewSet(viewsets.ModelViewSet):
    serializer_class = UniversityProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        return UniversityProfile.objects.select_related("user")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=120)
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(
        choices=[User.Role.STUDENT, User.Role.TEACHER, User.Role.UNIVERSITY],
        default=User.Role.STUDENT,
    )
    institution_name = serializers.CharField(
        max_length=160, required=False, allow_blank=True,
        help_text="Required when role is 'university'.",
    )

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate(self, attrs):
        if attrs["role"] == User.Role.UNIVERSITY and not attrs.get("institution_name"):
            raise serializers.ValidationError({"institution_name": "This field is required for universities."})
        return attrs

    def create(self, validated_data):
        role = validated_data["role"]
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"],
            role=role,
        )
        if role == User.Role.STUDENT:
            StudentProfile.objects.create(user=user)
        elif role == User.Role.TEACHER:
            TeacherProfile.objects.create(user=user)
        else:
            UniversityProfile.objects.create(
                user=user, name=validated_data["institution_name"]
            )
        return user


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {"token": token.key, "user": UserSummarySerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSummarySerializer

    def get_object(self):
        return self.request.user
