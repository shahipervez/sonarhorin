from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import HttpResponseRedirect, JsonResponse
from django.urls import include, path


def root(request):
    """:8000 is only the API. A person who opens it lands on the website instead of a Django 404."""
    if request.headers.get("Accept", "").startswith("application/json"):
        return JsonResponse({"service": "Sonarhorin API", "website": settings.SITE_URL, "health": "/api/health/"})
    return HttpResponseRedirect(settings.SITE_URL)


admin.site.site_header = "Sonarhorin Admin"
admin.site.site_title = "Sonarhorin"

urlpatterns = [
    path("", root),
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/", include("apps.core.urls")),
    path("api/cv/", include("apps.cv.urls")),
    path("api/assessments/", include("apps.assessments.urls")),
    path("api/interviews/", include("apps.interviews.urls")),
    path("api/programs/", include("apps.programs.urls")),
    path("api/certificates/", include("apps.certifications.urls")),
    path("api/stories/", include("apps.stories.urls")),
    path("api/jobs/", include("apps.jobs.urls")),
    path("api/portfolio/", include("apps.portfolio.urls")),
    path("api/network/", include("apps.network.urls")),
    path("api/startups/", include("apps.startups.urls")),
    path("api/career/", include("apps.career.urls")),
    path("api/console/", include("apps.console.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
