from django.urls import path

from . import views

urlpatterns = [
    path("site/", views.SiteView.as_view()),
    path("employer/me/", views.EmployerMe.as_view()),
    path("employer/company/", views.EmployerCompany.as_view()),
    path("employer/company/logo/", views.EmployerLogo.as_view()),
    path("employer/jobs/", views.EmployerJobs.as_view()),
    path("employer/jobs/<int:pk>/", views.EmployerJob.as_view()),
    path("employer/applicants/", views.EmployerApplicants.as_view()),
    path("employer/applicants/<int:pk>/", views.EmployerApplicants.as_view()),
    path("admin/stats/", views.AdminStats.as_view()),
    path("admin/users/", views.AdminUsers.as_view()),
    path("admin/users/<int:pk>/", views.AdminUser.as_view()),
    path("admin/users/<int:pk>/reset-link/", views.AdminResetLink.as_view()),
    path("admin/employers/", views.AdminEmployers.as_view()),
    path("admin/employers/<int:pk>/<str:action>/", views.AdminEmployerAction.as_view()),
    path("admin/jobs/", views.AdminReviewJobs.as_view()),
    path("admin/jobs/<int:pk>/<str:action>/", views.AdminReviewJob.as_view()),
    path("admin/settings/", views.AdminSettings.as_view()),
    path("admin/import/", views.AdminRunImport.as_view()),
]
