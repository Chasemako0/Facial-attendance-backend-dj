# timetable/urls.py

from django.urls import path
from .views import LecturerTimetableView, StudentTimetableView

urlpatterns = [
    path('my-schedule/', LecturerTimetableView.as_view(), name='lecturer-timetable'),
    path('me/', StudentTimetableView.as_view(), name='student-timetable'),
]
