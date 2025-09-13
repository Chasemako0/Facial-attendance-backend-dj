from rest_framework import serializers
from .models import Session, StudentAttendance
from student.models import Student


class SessionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer used when creating a session.
    """
    class Meta:
        model = Session
        fields = [
            'id', 'venue', 'duration', 'location',
            'meeting_id', 'passcode', 'created_at', 'is_active'
        ]
        read_only_fields = ['id', 'meeting_id', 'passcode', 'created_at', 'is_active']


class StudentInfoSerializer(serializers.ModelSerializer):
    """
    Nested serializer to return basic student details with full name.
    """
    name = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = ['name', 'index_number', 'programme', 'level', 'group']

    def get_name(self, obj):
        return obj.user.get_full_name()


class AttendanceListSerializer(serializers.ModelSerializer):
    """
    Serializer for listing student attendance entries.
    Includes nested student data.
    """
    student = StudentInfoSerializer()

    class Meta:
        model = StudentAttendance
        fields = ['student', 'joined_at']


class SessionDetailSerializer(serializers.ModelSerializer):
    """
    Serializer for detailed session views (lecturer and student side).
    Includes `is_active` to determine if session is ongoing.
    """
    class Meta:
        model = Session
        fields = [
            'id', 'venue', 'duration', 'location',
            'meeting_id', 'passcode', 'created_at', 'is_active'
        ]

class AttendanceLogSerializer(serializers.ModelSerializer):
    course_name = serializers.SerializerMethodField()
    course_code = serializers.SerializerMethodField()
    attendees = serializers.SerializerMethodField()
    absentees = serializers.SerializerMethodField()
    date = serializers.DateTimeField(source='created_at', format="%Y-%m-%d")

    class Meta:
        model = Session
        fields = [
            'id',
            'course_name',
            'course_code',
            'date',
            'attendees',
            'absentees',
        ]

    def get_course_name(self, obj):
        return getattr(obj.course, 'name', 'N/A')

    def get_course_code(self, obj):
        return getattr(obj.course, 'code', 'N/A')

    def get_attendees(self, obj):
        return StudentAttendance.objects.filter(session=obj).count()

    def get_absentees(self, obj):
        total_students = Student.objects.all().count()
        attended = StudentAttendance.objects.filter(session=obj).count()
        return total_students - attended