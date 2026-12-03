from django import forms
from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.widgets import UnfoldAdminRadioSelectWidget, UnfoldAdminTextInputWidget

from .models import CoachMessage, CoachQuestion, InterviewKit, MockInterview, PracticeAttempt, Resume, TailoredResume


@admin.register(Resume)
class ResumeAdmin(ModelAdmin):
    list_display = ["user", "title", "is_primary", "updated_at"]
    search_fields = ["user__email", "title"]
    exclude = ["text"]  # personal data: not shown in admin lists


@admin.register(TailoredResume)
class TailoredAdmin(ModelAdmin):
    list_display = ["user", "job_title", "company", "template", "ai", "created_at"]
    search_fields = ["user__email", "job_title", "company"]


@admin.register(InterviewKit)
class KitAdmin(ModelAdmin):
    list_display = ["user", "job_title", "company", "ai", "created_at"]
    search_fields = ["user__email", "job_title", "company"]


admin.site.register(PracticeAttempt, ModelAdmin)
admin.site.register(CoachMessage, ModelAdmin)


class CoachQuestionForm(forms.ModelForm):
    """Four answer boxes + 'which one is right' instead of raw JSON."""
    option_a = forms.CharField(label="Answer A", max_length=200, widget=UnfoldAdminTextInputWidget)
    option_b = forms.CharField(label="Answer B", max_length=200, widget=UnfoldAdminTextInputWidget)
    option_c = forms.CharField(label="Answer C", max_length=200, widget=UnfoldAdminTextInputWidget)
    option_d = forms.CharField(label="Answer D", max_length=200, widget=UnfoldAdminTextInputWidget)
    correct = forms.TypedChoiceField(label="Correct answer", coerce=int, choices=[(0, "A"), (1, "B"), (2, "C"), (3, "D")],
                                     widget=UnfoldAdminRadioSelectWidget, help_text="Options are shuffled for every candidate.")

    class Meta:
        model = CoachQuestion
        fields = ["text", "area", "skills", "difficulty", "explanation", "active"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        opts = self.instance.options if isinstance(self.instance.options, list) else []
        for i, f in enumerate(["option_a", "option_b", "option_c", "option_d"]):
            self.fields[f].initial = opts[i] if i < len(opts) else ""
        self.fields["correct"].initial = self.instance.answer_index or 0

    def save(self, commit=True):
        d = self.cleaned_data
        self.instance.options = [d["option_a"].strip(), d["option_b"].strip(), d["option_c"].strip(), d["option_d"].strip()]
        self.instance.answer_index = d["correct"]
        return super().save(commit)


@admin.register(CoachQuestion)
class CoachQuestionAdmin(ModelAdmin):
    form = CoachQuestionForm
    list_display = ["text", "area", "skills", "level", "right_answer", "active"]
    list_editable = ["active"]
    list_filter = ["area", "difficulty", "active"]
    list_filter_submit = True
    search_fields = ["text", "skills"]
    fieldsets = [
        ("Question", {"fields": ["text", "area", "skills", "difficulty", "active"],
                      "description": "Skills empty = asked for every job. Otherwise only for jobs that mention one of them."}),
        ("Answers", {"fields": ["option_a", "option_b", "option_c", "option_d", "correct", "explanation"]}),
    ]

    @display(description="Level", label={"Easy": "success", "Medium": "warning", "Hard": "danger"})
    def level(self, q):
        return q.get_difficulty_display()

    @display(description="Right answer")
    def right_answer(self, q):
        try:
            return q.options[q.answer_index]
        except (IndexError, TypeError, KeyError):
            return "—"


@admin.register(MockInterview)
class MockInterviewAdmin(ModelAdmin):
    list_display = ["user", "job_title", "company", "score_badge", "stage", "created_at"]
    list_filter = ["stage"]
    search_fields = ["user__email", "job_title", "company"]
    readonly_fields = ["user", "kit", "resume", "job", "job_title", "company", "config", "stage", "answers", "report", "score",
                       "created_at", "finished_at"]
    exclude = ["mcq_pool", "open_pool", "current", "job_text"]

    def has_add_permission(self, request):
        return False

    @display(description="Score", label=True)
    def score_badge(self, m):
        return "—" if m.score is None else m.score
