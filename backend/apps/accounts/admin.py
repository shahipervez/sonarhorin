from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import User


class UserCreation(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "full_name", "major")


class UserChange(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChange
    add_form = UserCreation
    change_password_form = AdminPasswordChangeForm
    ordering = ["-date_joined"]
    list_display = ["email", "full_name", "role_badge", "major", "university", "is_active", "date_joined"]
    list_filter = ["is_employer", "is_staff", "is_active", "major", "track"]
    list_filter_submit = True
    search_fields = ["email", "full_name", "phone", "university"]
    actions = ["send_reset_link", "block", "unblock"]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"classes": ["tab"], "fields": ("full_name", "phone", "headline", "major", "university", "graduation_year", "cgpa",
                                                    "skills", "linkedin", "github", "track")}),
        ("Role & access", {"classes": ["tab"], "fields": ("is_active", "is_employer", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"classes": ["tab"], "fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "full_name", "major", "password1", "password2")}),)

    @display(description="Role", label={"admin": "danger", "employer": "success", "seeker": "info"})
    def role_badge(self, u):
        return u.role

    @admin.action(description="Copy a password-reset link (shown at the top)")
    def send_reset_link(self, request, queryset):
        from .password_reset import reset_link
        for u in queryset[:10]:
            self.message_user(request, f"{u.email}: {reset_link(u)}  (works once, 24 h)")

    @admin.action(description="Block (can't sign in)")
    def block(self, request, queryset):
        n = queryset.exclude(is_staff=True).update(is_active=False)
        self.message_user(request, f"Blocked {n} account(s). Admin accounts are never blocked from here.")

    @admin.action(description="Unblock")
    def unblock(self, request, queryset):
        self.message_user(request, f"Unblocked {queryset.update(is_active=True)} account(s).")


admin.site.unregister(Group)


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass
