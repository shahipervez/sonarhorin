"""Employer accounts (verified before they can post) and site-wide settings the admin edits from the dashboard."""
import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def hex_color(v):
    if not HEX.match(v or ""):
        raise ValidationError("Use a colour like #4B2FD6.")


class EmployerProfile(models.Model):
    """Someone who signed up to hire. An admin checks the company before they can post jobs or see applicants."""

    STATUS = [("pending", "Waiting for verification"), ("approved", "Verified"), ("rejected", "Rejected")]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="employer_profile")
    company = models.ForeignKey("jobs.Company", null=True, blank=True, on_delete=models.SET_NULL, related_name="employer_profiles")
    company_name = models.CharField(max_length=140)
    designation = models.CharField(max_length=100, blank=True)
    company_website = models.URLField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    note = models.CharField(max_length=300, blank=True, help_text="Shown to the employer (e.g. why it was rejected).")
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.company_name} · {self.user} ({self.status})"


class SiteSettings(models.Model):
    """One row. Colours and the announcement bar are applied to the whole site; the switches control employers."""

    primary_color = models.CharField(max_length=7, default="#4B2FD6", validators=[hex_color])
    secondary_color = models.CharField(max_length=7, default="#6B4EFF", validators=[hex_color])
    accent_color = models.CharField(max_length=7, default="#FFC23D", validators=[hex_color])
    theme = models.JSONField(default=dict, blank=True, help_text="Any site colour (see apps/console/theme.py) → #RRGGBB.")
    announcement = models.CharField(max_length=200, blank=True)
    announcement_link = models.URLField(blank=True)
    allow_employer_signup = models.BooleanField(default=True)
    review_employer_jobs = models.BooleanField(default=True, help_text="New jobs from employers wait for an admin before going live.")
    # Interview Coach — timed mock interview
    coach_mcq_seconds = models.PositiveSmallIntegerField("Rapid-fire: seconds per question", default=4,
                                                         validators=[MinValueValidator(2), MaxValueValidator(60)])
    coach_mcq_count = models.PositiveSmallIntegerField("Rapid-fire: questions", default=8,
                                                       validators=[MinValueValidator(0), MaxValueValidator(20)])
    coach_think_seconds = models.PositiveSmallIntegerField("Interview: seconds to start answering", default=4,
                                                           validators=[MinValueValidator(2), MaxValueValidator(60)])
    coach_answer_seconds = models.PositiveSmallIntegerField("Interview: seconds to answer", default=60,
                                                            validators=[MinValueValidator(15), MaxValueValidator(300)])
    coach_open_count = models.PositiveSmallIntegerField("Interview: questions", default=3,
                                                        validators=[MinValueValidator(0), MaxValueValidator(8)])
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = verbose_name_plural = "Site settings"

    def save(self, *a, **kw):
        self.pk = 1
        super().save(*a, **kw)

    def __str__(self):
        return "Site settings"

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
