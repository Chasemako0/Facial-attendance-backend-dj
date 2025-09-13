# timetable/admin.py

from django.contrib import admin
from .models import Timetable, StudentTimetable


@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ('lecturer', 'course_name', 'course_code', 'date', 'start_time', 'end_time', 'location')
    list_filter = ('lecturer', 'date')
    search_fields = ('course_name', 'course_code', 'lecturer__user__username')


@admin.register(StudentTimetable)
class StudentTimetableAdmin(admin.ModelAdmin):
    list_display = ('day', 'time', 'level', 'group', 'course', 'lecturer', 'venue')
    list_filter = ('day', 'time', 'level', 'group', 'course')
    search_fields = ('lecturer', 'venue', 'course__name', 'course__code')
