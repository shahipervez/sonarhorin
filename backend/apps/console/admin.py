from django import forms
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.widgets import UnfoldAdminColorInputWidget

from .models import EmployerProfile, SiteSettings
from .theme import TOKENS, clean_theme

THEME_LABELS = {
    "primary": "Primary (buttons, links)", "secondary": "Secondary", "accent": "Accent (badges, yellow buttons)", "gold": "Gold",
    "violet": "Violet (gradient start)", "pink": "Pink (gradient middle)", "coral": "Coral", "sky": "Sky blue", "danger": "Danger / errors",
    "background": "Page background", "card": "Cards", "heading": "Headings", "text": "Body text", "muted": "Muted text", "border": "Borders",
    "navBg": "Top bar background", "navPill": "Menu pill", "signin": "Sign-in button", "scBg": "Startup page · background",
    "scCard": "Startup page · cards", "scNavy": "Startup page · headings", "scPink": "Startup page · main colour",
    "scCoral": "Startup page · second colour", "cxBg": "CV Studio & Coach · background", "cxFg": "CV Studio & Coach · text",
    "cxGold": "CV Studio & Coach · gold", "cxVio": "CV Studio & Coach · violet",
}
BRAND = {"primary": "primary_color", "secondary": "secondary_color", "accent": "accent_color"}
THEME_KEYS = [k for k in THEME_LABELS if k in TOKENS and k not in BRAND]


@admin.register(EmployerProfile)
class EmployerProfileAdmin(ModelAdmin):
    list_display = ["company_name", "user", "designation", "status_badge", "company", "created_at"]
    list_filter = ["status"]
    search_fields = ["company_name", "user__email", "user__full_name"]
    raw_id_fields = ["user", "company"]
    actions = ["approve", "reject"]

    @display(description="Status", label={"Waiting for verification": "warning", "Verified": "success", "Rejected": "danger"})
    def status_badge(self, p):
        return p.get_status_display()

    @admin.action(description="✓ Verify — link to their company")
    def approve(self, request, queryset):
        from .views import approve_employer
        for p in queryset.select_related("user"):
            approve_employer(p)
        self.message_user(request, f"Verified {queryset.count()} employer(s).")

    @admin.action(description="✗ Reject")
    def reject(self, request, queryset):
        self.message_user(request, f"Rejected {queryset.update(status='rejected', reviewed_at=timezone.now())} employer(s).")


class _ThemeFieldsMixin(forms.Form):
    pass


for _k in THEME_KEYS:  # admin needs the colour fields declared on the class, not only added in __init__
    _ThemeFieldsMixin.base_fields[f"t_{_k}"] = forms.CharField(label=THEME_LABELS[_k], required=False,
                                                               widget=UnfoldAdminColorInputWidget, help_text="Empty = default")
    _ThemeFieldsMixin.declared_fields[f"t_{_k}"] = _ThemeFieldsMixin.base_fields[f"t_{_k}"]


class SiteSettingsForm(_ThemeFieldsMixin, forms.ModelForm):
    """Every site colour as a colour picker (stored in SiteSettings.theme), plus the rest of the settings."""

    class Meta:
        model = SiteSettings
        exclude = ["theme"]
        widgets = {f: UnfoldAdminColorInputWidget for f in BRAND.values()}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        theme = self.instance.theme or {}
        for k in THEME_KEYS:
            self.fields[f"t_{k}"].initial = theme.get(k, "")

    def clean(self):
        data = super().clean()
        theme, errors = clean_theme({k: data.get(f"t_{k}") or "" for k in THEME_KEYS})
        if errors:
            raise forms.ValidationError(errors)
        self.cleaned_theme = theme
        return data

    def save(self, commit=True):
        self.instance.theme = self.cleaned_theme
        return super().save(commit)


@admin.register(SiteSettings)
class SiteSettingsAdmin(ModelAdmin):
    """One row of settings — opens straight into the form."""
    form = SiteSettingsForm
    fieldsets = [
        ("Brand colours", {"fields": list(BRAND.values()), "description": "Change and save — every visitor sees the new colours."}),
        ("Page & top bar colours", {"classes": ["collapse"], "fields": [f"t_{k}" for k in THEME_KEYS if not k.startswith(("sc", "cx"))]}),
        ("Startup page colours", {"classes": ["collapse"], "fields": [f"t_{k}" for k in THEME_KEYS if k.startswith("sc")]}),
        ("CV Studio & Interview Coach colours", {"classes": ["collapse"], "fields": [f"t_{k}" for k in THEME_KEYS if k.startswith("cx")]}),
        ("Announcement bar", {"fields": ["announcement", "announcement_link"]}),
        ("Employers", {"fields": ["allow_employer_signup", "review_employer_jobs"]}),
        ("Interview Coach — timed mock interview", {"fields": [("coach_mcq_seconds", "coach_mcq_count"),
                                                               ("coach_think_seconds", "coach_answer_seconds", "coach_open_count")],
                                                    "description": "Rapid-fire seconds per question, and how fast candidates must start answering."}),
    ]

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        return redirect(reverse("admin:console_sitesettings_change", args=[SiteSettings.get().pk]))
