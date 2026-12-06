from rest_framework.permissions import BasePermission


def employer_company(user):
    """The company a verified employer manages, else None."""
    if not (user and user.is_authenticated and user.is_employer and user.is_active):
        return None
    p = getattr(user, "employer_profile", None)
    if not p or p.status != "approved" or not p.company_id:
        return None
    return p.company


class IsVerifiedEmployer(BasePermission):
    message = "Only verified employer accounts can use the employer panel."

    def has_permission(self, request, view):
        return employer_company(request.user) is not None


class IsStaff(BasePermission):
    message = "Admins only."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_active and u.is_staff)
