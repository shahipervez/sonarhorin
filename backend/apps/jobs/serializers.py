from rest_framework import serializers

from .models import AutoApplySettings, Company, Job, JobApplication


class CompanyMini(serializers.ModelSerializer):
    logo = serializers.SerializerMethodField()
    logo_fallbacks = serializers.SerializerMethodField()
    linkedin_jobs_url = serializers.SerializerMethodField()

    def get_linkedin_jobs_url(self, c):
        from .models import linkedin_jobs_link
        return linkedin_jobs_link(c)

    def get_logo_fallbacks(self, c):
        from .logos import logo_fallbacks
        return logo_fallbacks(c)

    class Meta:
        model = Company
        fields = ["id", "name", "slug", "city", "industry", "color", "is_partner", "website", "careers_url", "linkedin_jobs_url", "logo", "logo_fallbacks"]

    def get_logo(self, c):
        """Only the company's real logo / site icon (logos.logo_url) — never a drawn placeholder."""
        from .logos import logo_url
        return logo_url(c, self.context.get("request"))


class JobSerializer(serializers.ModelSerializer):
    company = CompanyMini(read_only=True)
    channel = serializers.SerializerMethodField()
    job_type_label = serializers.CharField(source="get_job_type_display", read_only=True)
    major_list = serializers.ListField(read_only=True)
    my_status = serializers.SerializerMethodField()
    category = serializers.SerializerMethodField()
    source_site = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = ["id", "title", "company", "location", "remote", "job_type", "job_type_label", "major_list", "experience_max_years", "experience_stated", "source_site",
                  "salary_min", "salary_max", "description", "requirements", "channel", "apply_url", "posted_at", "deadline", "source", "source_url", "my_status",
                  "category"]

    def get_source_site(self, j):
        return ""  # the site never names job boards on cards — every job applies from Sonarhorin or the company itself

    def _board(self, j):
        """Job board the posting was taken from (shown as "via …"), "" for company career pages / ATS."""
        u = (j.source_url or "").lower()
        for host, name in (("nextjobz.com.bd", "NextJobz"), ("himalayas.app", "Himalayas"), ("jobicy.com", "Jobicy"), ("linkedin.com", "LinkedIn")):
            if host in u:
                return name
        return ""

    def get_category(self, j):
        from .categories import LABELS, categorize
        cid = categorize(j)
        en, bn = LABELS.get(cid, ("Other roles", "অন্যান্য"))
        return {"id": cid, "en": en, "bn": bn}

    def get_channel(self, j):
        return j.effective_channel()

    def get_my_status(self, j):
        apps = self.context.get("my_apps") or {}
        return apps.get(j.id)


class ApplicationSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = JobApplication
        fields = ["id", "job", "channel", "status", "status_label", "auto", "cover_letter", "error", "created_at", "sent_at"]


class AutoApplySerializer(serializers.ModelSerializer):
    class Meta:
        model = AutoApplySettings
        fields = ["enabled", "majors", "locations", "job_types", "min_salary", "remote_only", "max_per_day", "channels", "note", "last_run"]
        read_only_fields = ["last_run"]

    def validate_max_per_day(self, v):
        return max(1, min(v, 20))

    def validate_channels(self, v):
        ok = [c for c in v.split(",") if c in ("partner", "email", "ats")]
        return ",".join(ok) or "partner"
