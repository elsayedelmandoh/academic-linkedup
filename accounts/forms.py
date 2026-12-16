from django import forms

from matching.models import Skill

from .models import StudentProfile, TeacherProfile


class SkillChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return obj.name


class StudentProfileForm(forms.ModelForm):
    skills = SkillChoiceField(
        queryset=Skill.objects.all(), widget=forms.CheckboxSelectMultiple, required=False
    )
    interests = SkillChoiceField(
        queryset=Skill.objects.all(), widget=forms.CheckboxSelectMultiple, required=False
    )

    class Meta:
        model = StudentProfile
        fields = ["headline", "bio", "city", "degree", "graduation_year", "skills", "interests"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4}),
            "headline": forms.TextInput(attrs={"placeholder": "MSc student in data science"}),
            "city": forms.TextInput(attrs={"placeholder": "Cairo"}),
            "degree": forms.TextInput(attrs={"placeholder": "BSc Computer Science"}),
        }


class TeacherProfileForm(forms.ModelForm):
    subjects = SkillChoiceField(
        queryset=Skill.objects.all(), widget=forms.CheckboxSelectMultiple, required=False
    )

    class Meta:
        model = TeacherProfile
        fields = ["headline", "bio", "city", "degree", "years_experience", "subjects"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}
