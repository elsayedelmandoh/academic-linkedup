from django.contrib import admin

from .models import Match, Skill


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ("opportunity", "student", "teacher", "score", "computed_at")
    list_filter = ("opportunity",)
