from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/students/', include('student.urls')),
    path('api/auth/', include('authentication.urls')),
    path('api/sessions/', include('attendance.urls')),
    path("api/timetable/", include("timetable.urls")),
    path('api/lecturers/', include('lecturer.urls')),




]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
