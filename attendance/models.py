from django.utils import timezone
from django.db import models
import random
import string
from lecturer.models import Lecturer, Course
from student.models import Student

def generate_meeting_id():
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=8))

def generate_passcode():
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=6))

class Session(models.Model):
    lecturer = models.ForeignKey(Lecturer, on_delete=models.CASCADE, related_name="sessions")
    course = models.ForeignKey('lecturer.Course', on_delete=models.CASCADE, related_name="sessions")
    meeting_id = models.CharField(max_length=20, unique=True, default=generate_meeting_id)
    passcode = models.CharField(max_length=6, default=generate_passcode)
    venue = models.CharField(max_length=10)
    duration = models.PositiveIntegerField(help_text="Duration in minutes")
    location = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.meeting_id} - {self.lecturer.user.get_full_name()}"

class StudentAttendance(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="attendances")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="session_attendances")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('session', 'student')

    def __str__(self):
        return f"{self.student.index_number} - {self.session.meeting_id}"

class AttendancePenalty(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    missed_count = models.PositiveIntegerField(default=0)
    is_blocked = models.BooleanField(default=False)
    last_updated = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('student', 'course')

