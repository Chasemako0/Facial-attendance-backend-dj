# timetable/models.py

from django.db import models
from lecturer.models import Lecturer, Course


class Timetable(models.Model):
    """Timetable entry for lecturers."""
    lecturer = models.ForeignKey(Lecturer, on_delete=models.CASCADE, related_name='timetable')
    course_name = models.CharField(max_length=100)
    course_code = models.CharField(max_length=50)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.course_name} ({self.course_code}) - {self.lecturer.user.get_full_name()}"


class StudentTimetable(models.Model):
    """Structured timetable entry for a student group."""
    DAY_CHOICES = [
        ('Monday', 'Monday'), ('Tuesday', 'Tuesday'), ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'), ('Friday', 'Friday'), ('Saturday', 'Saturday'),
    ]

    TIME_SLOTS = [
        ('7AM - 9AM', '7AM - 9AM'),
        ('9AM - 11AM', '9AM - 11AM'),
        ('11AM - 1PM', '11AM - 1PM'),
        ('1PM - 3PM', '1PM - 3PM'),
        ('3PM - 5PM', '3PM - 5PM'),
    ]

    day = models.CharField(choices=DAY_CHOICES, max_length=10)
    time = models.CharField(choices=TIME_SLOTS, max_length=20)
    level = models.IntegerField()
    group = models.CharField(max_length=10)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    lecturer = models.CharField(max_length=100)
    venue = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.day} {self.time} - {self.course.code}"
