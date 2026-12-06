"""Forgot password: email a one-time link (Django's signed token — expires after PASSWORD_RESET_TIMEOUT, dies once the
password changes). Phone-only accounts have no real inbox, so an admin can create the link and send it to them."""
import logging

from django.conf import settings
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

User = get_user_model()
sec_log = logging.getLogger("security")
PHONE_DOMAIN = "@phone.sonarhorin.com"
GENERIC = "If an account uses that email, a reset link is on its way. Check your inbox (and spam)."


def reset_link(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    return f"{settings.SITE_URL.rstrip('/')}/reset-password/{uid}/{default_token_generator.make_token(user)}"


class ForgotPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        if "@" not in email:
            return Response({"detail": "Enter the email you signed up with."}, status=400)
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user and not user.email.endswith(PHONE_DOMAIN):
            link = reset_link(user)
            body = (f"Hi {user.full_name or 'there'},\n\nSomeone (hopefully you) asked to reset your Sonarhorin password.\n"
                    f"Open this link to choose a new one — it works once and expires in "
                    f"{settings.PASSWORD_RESET_TIMEOUT // 3600} hours:\n\n{link}\n\nDidn't ask? Ignore this email; your password stays the same.")
            try:
                send_mail("Reset your Sonarhorin password", body, None, [user.email])
                sec_log.info("password reset mail user=%s", user.pk)
            except Exception:  # never reveal whether the account exists, even when SMTP fails
                sec_log.exception("password reset mail failed user=%s", user.pk)
        return Response({"detail": GENERIC})


class ResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
        bad = Response({"detail": "This reset link is invalid or has expired. Ask for a new one."}, status=400)
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(request.data.get("uid", ""))), is_active=True)
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            return bad
        if not default_token_generator.check_token(user, request.data.get("token", "")):
            return bad
        new = request.data.get("new_password", "")
        try:
            password_validation.validate_password(new, user)
        except Exception as e:
            return Response({"detail": " ".join(getattr(e, "messages", [str(e)]))}, status=400)
        user.set_password(new)
        user.save(update_fields=["password"])
        for t in OutstandingToken.objects.filter(user=user):  # sign out everywhere
            BlacklistedToken.objects.get_or_create(token=t)
        sec_log.info("password reset done user=%s", user.pk)
        return Response({"detail": "Password changed. Sign in with your new password."})
