from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

CHANNELS = [
    ("partner", "1-click (partner employer)"),
    ("ats", "1-click into the company's own ATS (Greenhouse/Lever key)"),
    ("email", "Email apply"),
    ("portal", "Company career portal (assisted)"),
]
JOB_TYPES = [("full_time", "Full-time"), ("trainee", "Trainee / MTO"), ("internship", "Internship"), ("part_time", "Part-time")]


class Company(models.Model):
    ATS = [("none", "None"), ("custom", "Own career site"), ("bdjobs", "Bdjobs"), ("greenhouse", "Greenhouse"), ("lever", "Lever"),
           ("workable", "Workable"), ("smartrecruiters", "SmartRecruiters"), ("ashby", "Ashby"), ("recruitee", "Recruitee"),
           ("careerpage", "Own careers page (JobPosting data)"), ("workday", "Workday"),
           ("gpcareer", "Grameenphone career API"), ("gsheet", "Public Google Sheet (opensheet JSON)"), ("other", "Other")]
    name = models.CharField(max_length=140, unique=True)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    website = models.URLField(blank=True)
    careers_url = models.URLField(blank=True, help_text="Public careers page (used by `import_jobs`).")
    industry = models.CharField(max_length=80, blank=True)
    city = models.CharField(max_length=60, blank=True, default="Dhaka")
    color = models.CharField(max_length=7, default="#FFC23D")
    about = models.TextField(blank=True, max_length=1500, help_text="Short company description (editable by its verified employers).")
    verified = models.BooleanField(default=False, help_text="An admin checked this employer account belongs to the company.")
    is_partner = models.BooleanField(default=False, help_text="Receives applications directly inside Sonarhorin (1-click).")
    logo = models.ImageField(upload_to="logos/", blank=True, help_text="Square or wide PNG/SVG-like logo on a transparent background.")
    featured = models.BooleanField(default=False, help_text="Pin to the front of the Featured Companies strip.")
    apply_email = models.EmailField(blank=True, help_text="Default HR inbox for email-apply jobs.")
    ats = models.CharField(max_length=20, choices=ATS, default="custom")
    linkedin_jobs_url = models.URLField(max_length=300, blank=True, help_text="The company's jobs on LinkedIn, e.g. "
                                        "https://www.linkedin.com/company/<name>/jobs/. Only a link — candidates apply on LinkedIn. "
                                        "Empty: a LinkedIn job search for the company name in Bangladesh is shown.")
    # ---- automatic import from the company's public job board (apps/jobs/ats.py) ----
    ats_slug = models.CharField(max_length=120, blank=True, help_text="Board token / site name: boards.greenhouse.io/<slug>, "
                                "jobs.lever.co/<slug>, apply.workable.com/<slug>, jobs.smartrecruiters.com/<slug>, jobs.ashbyhq.com/<slug>, "
                                "<slug>.recruitee.com. For 'Own careers page' fill careers_url instead.")
    auto_import = models.BooleanField(default=False, help_text="Pull this company's openings every hour.")
    bd_only = models.BooleanField(default=True, help_text="Only import jobs located in Bangladesh or remote-from-Bangladesh.")
    ats_api_key = models.CharField(max_length=200, blank=True, help_text="SECRET. Given by the company (Greenhouse Job Board API key "
                                   "or Lever postings key) so candidates can apply in one click from Sonarhorin. Never exposed by the API.")
    last_imported_at = models.DateTimeField(null=True, blank=True)
    logo_blob = models.BinaryField(null=True, blank=True, editable=False,
                                   help_text="The real logo's bytes, kept in the database so it survives restarts/redeploys.")
    logo_mime = models.CharField(max_length=40, blank=True, editable=False)
    website_lookup_at = models.DateTimeField(null=True, blank=True, help_text="When we last looked up the official website on Wikidata.")
    import_error = models.CharField(max_length=300, blank=True)
    logo_source = models.URLField(max_length=500, blank=True, help_text="Where the real logo was downloaded from (company site / favicon).")
    employer_users = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="companies",
                                            help_text="Employer accounts that can see applicants.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Companies"

    def save(self, *a, **kw):
        if not self.slug:
            self.slug = slugify(self.name)[:150] or f"company-{timezone.now().timestamp():.0f}"
        super().save(*a, **kw)

    def __str__(self):
        return self.name


def linkedin_jobs_link(company):
    """Where candidates see this company's LinkedIn posts and apply there (a link only — LinkedIn is never scraped)."""
    if company.linkedin_jobs_url:
        return company.linkedin_jobs_url
    from urllib.parse import urlencode
    return "https://www.linkedin.com/jobs/search/?" + urlencode({"keywords": company.name, "location": "Bangladesh"})


class Job(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=160)
    location = models.CharField(max_length=100, default="Dhaka")
    job_type = models.CharField(max_length=12, choices=JOB_TYPES, default="full_time")
    remote = models.BooleanField(default=False)
    majors = models.CharField(max_length=120, blank=True, help_text="Comma separated, blank = any major")
    experience_max_years = models.PositiveSmallIntegerField(default=0, help_text="0–1 = fresher friendly")
    experience_stated = models.BooleanField(default=True, help_text="False when the posting doesn't say — the UI then shows 'see posting'")
    salary_min = models.PositiveIntegerField(null=True, blank=True, help_text="BDT / month")
    salary_max = models.PositiveIntegerField(null=True, blank=True)
    description = models.TextField(blank=True)
    requirements = models.JSONField(default=list, blank=True)
    apply_channel = models.CharField(max_length=8, choices=CHANNELS, default="portal")
    apply_url = models.URLField(blank=True, help_text="Career-portal link for portal jobs")
    apply_email = models.EmailField(blank=True, help_text="Overrides the company inbox for email jobs")
    source = models.CharField(max_length=10, choices=[("partner", "Posted by partner"), ("admin", "Added by admin"), ("import", "Imported from careers page")], default="admin")
    source_url = models.URLField(blank=True)
    external_id = models.CharField(max_length=200, blank=True)
    posted_at = models.DateTimeField(default=timezone.now)
    deadline = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    REVIEW = [("approved", "Live"), ("pending", "Waiting for review"), ("rejected", "Rejected")]
    review = models.CharField(max_length=10, choices=REVIEW, default="approved", help_text="Employer-posted jobs wait for an admin.")
    review_note = models.CharField(max_length=300, blank=True)
    posted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="posted_jobs")
    updated_at = models.DateTimeField(auto_now=True, null=True)
    apply_checked_at = models.DateTimeField(null=True, blank=True, editable=False,
                                            help_text="When the posting was last read for a 'send your CV to …' address.")

    class Meta:
        ordering = ["-posted_at"]
        constraints = [models.UniqueConstraint(fields=["company", "external_id"], condition=~models.Q(external_id=""), name="uniq_job_external_id")]

    def __str__(self):
        return f"{self.title} — {self.company}"

    @property
    def major_list(self):
        return [m.strip() for m in self.majors.split(",") if m.strip()]

    @property
    def inbox(self):
        return self.apply_email or self.company.apply_email

    @property
    def is_open(self):
        return self.is_active and (self.deadline is None or self.deadline >= timezone.localdate())

    AGGREGATORS = ("nextjobz.com.bd", "bdjobs.com", "linkedin.com", "himalayas.app", "jobicy.com")

    @property
    def best_apply_url(self):
        """Where to finish a portal application: the company's own careers page beats a job-board copy of the post."""
        own = self.company.careers_url
        url = self.apply_url or own
        if any(h in (url or "") for h in self.AGGREGATORS) and own and not any(h in own for h in self.AGGREGATORS):
            return own
        return url

    def effective_channel(self):
        """What actually happens when someone applies."""
        if self.apply_channel == "partner" and self.company.is_partner:
            return "partner"
        if self.apply_channel == "ats" and self.company.ats in ("greenhouse", "lever") and self.company.ats_api_key and self.external_id:
            return "ats"
        if self.apply_channel in ("partner", "email") and self.inbox:
            return "email"
        return "portal"


class AutoApplySettings(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="auto_apply")
    enabled = models.BooleanField(default=False)
    majors = models.CharField(max_length=120, blank=True, help_text="Blank = my own major")
    locations = models.CharField(max_length=200, blank=True, help_text="Comma separated, blank = anywhere")
    job_types = models.CharField(max_length=80, blank=True, default="full_time,trainee,internship")
    min_salary = models.PositiveIntegerField(null=True, blank=True)
    remote_only = models.BooleanField(default=False)
    max_per_day = models.PositiveSmallIntegerField(default=5)
    channels = models.CharField(max_length=40, default="partner,email", help_text="Auto-apply never submits to portals.")
    note = models.TextField(blank=True, max_length=600, help_text="A personal line added to every cover letter.")
    last_run = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Auto-apply for {self.user} ({'on' if self.enabled else 'off'})"


class JobApplication(models.Model):
    STATUS = [
        ("submitted", "Submitted to employer"),
        ("sent", "Emailed to HR"),
        ("needs_action", "Finish on company portal"),
        ("done", "Submitted on portal"),
        ("failed", "Failed"),
        ("withdrawn", "Withdrawn"),
        ("shortlisted", "Shortlisted"),
        ("interview", "Interview"),
        ("rejected", "Not selected"),
        ("hired", "Hired"),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="job_applications")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    channel = models.CharField(max_length=8, choices=CHANNELS)
    status = models.CharField(max_length=14, choices=STATUS)
    auto = models.BooleanField(default=False, help_text="Sent by auto-apply")
    cover_letter = models.TextField(blank=True)
    cv = models.ForeignKey("cv.CVAnalysis", null=True, blank=True, on_delete=models.SET_NULL)
    error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "job"], name="uniq_user_job_application")]

    def __str__(self):
        return f"{self.user} → {self.job} ({self.status})"


class JobFeed(models.Model):
    """A job feed (RSS / Atom / JSON Feed) that a job site or employer has GIVEN us permission to use —
    e.g. a partner feed from Bdjobs, NextJobz or a university career office. Jobs keep a link back to the source.
    Imported only while `permission_confirmed` is ticked: copying a site's listings without its permission breaks its terms."""
    KINDS = [("auto", "Detect"), ("rss", "RSS / Atom"), ("json", "JSON Feed")]
    name = models.CharField(max_length=80, help_text="Shown on each job as 'via <name>', e.g. Bdjobs, NextJobz.")
    url = models.URLField(max_length=500)
    kind = models.CharField(max_length=6, choices=KINDS, default="auto")
    enabled = models.BooleanField(default=True)
    permission_confirmed = models.BooleanField(default=False, help_text="Tick only when the site's terms or a written agreement allow "
                                               "showing its jobs here. Nothing is imported until this is ticked.")
    permission_note = models.CharField(max_length=300, blank=True, help_text="Where the permission comes from (agreement, e-mail, terms URL).")
    default_company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.SET_NULL, related_name="feeds",
                                        help_text="Use when the whole feed belongs to one employer.")
    last_run = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=300, blank=True)
    last_stats = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.name
