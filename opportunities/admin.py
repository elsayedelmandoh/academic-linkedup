from django.contrib import admin

from .models import Application, Opportunity


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = ("title", "university", "kind", "city", "is_active", "created_at")
    list_filter = ("kind", "level", "is_active", "university")
    search_fields = ("title", "description")
    filter_horizontal = ("skills",)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("opportunity", "applicant", "status", "created_at")
    list_filter = ("status",)
