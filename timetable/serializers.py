# timetable/serializers.py

from rest_framework import serializers
from .models import Timetable, StudentTimetable


class TimetableSerializer(serializers.ModelSerializer):
    """Serializer for lecturer-created timetable records."""
    class Meta:
        model = Timetable
        fields = '__all__'


class StudentTimetableSerializer(serializers.ModelSerializer):
    """Serializer for student-facing timetable display."""
    courseCode = serializers.CharField(source='course.code')
    subject = serializers.CharField(source='course.name')

    class Meta:
        model = StudentTimetable
        fields = ['day', 'time', 'courseCode', 'subject', 'lecturer', 'venue']
