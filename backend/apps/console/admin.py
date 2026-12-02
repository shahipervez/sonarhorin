from django.contrib import admin

from .models import EmployerProfile, SiteSettings


@admin.register(EmployerProfile)
class EmployerProfileAdmin(admin.ModelAdmin):
    list_display = ["company_name", "user", "designation", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["company_name", "user__email", "user__full_name"]
    raw_id_fields = ["user", "company"]


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ["primary_color", "accent_color", "announcement", "allow_employer_signup", "review_employer_jobs", "updated_at"]
