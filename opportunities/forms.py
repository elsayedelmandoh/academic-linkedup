from django import forms

from matching.models import Skill

from .models import Opportunity


class OpportunityForm(forms.ModelForm):
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        help_text="Pick the skills this opening asks for; the recommender ranks candidates on them.",
    )

    class Meta:
        model = Opportunity
        fields = ["title", "kind", "level", "city", "description", "skills"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Assistant lecturer, machine learning"}),
            "city": forms.TextInput(attrs={"placeholder": "Giza"}),
            "description": forms.Textarea(attrs={"rows": 5}),
        }
