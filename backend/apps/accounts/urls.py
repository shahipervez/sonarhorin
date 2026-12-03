from django.urls import path

from .password_reset import ForgotPasswordView, ResetPasswordView

from .views import ChangePasswordView, LoginView, LogoutView, MeView, ParseCVView, RefreshView, RegisterView

urlpatterns = [
    path("register/", RegisterView.as_view()),
    path("login/", LoginView.as_view()),
    path("refresh/", RefreshView.as_view()),
    path("logout/", LogoutView.as_view()),
    path("password/", ChangePasswordView.as_view()),
    path("password/forgot/", ForgotPasswordView.as_view()),
    path("password/reset/", ResetPasswordView.as_view()),
    path("me/", MeView.as_view()),
    path("parse-cv/", ParseCVView.as_view()),
]
