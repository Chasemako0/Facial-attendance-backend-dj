# timetable/views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from student.models import Student
from .models import Timetable, StudentTimetable
from .serializers import TimetableSerializer, StudentTimetableSerializer


class LecturerTimetableView(APIView):
    """API for lecturers to view their own timetable."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not hasattr(user, 'lecturer'):
            return Response({'error': 'You are not a lecturer.'}, status=403)

        schedule = Timetable.objects.filter(lecturer=user.lecturer).order_by('date', 'start_time')
        serializer = TimetableSerializer(schedule, many=True)
        return Response(serializer.data)


class StudentTimetableView(APIView):
    """API for students to view their own timetable."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            student = Student.objects.get(user=request.user)
        except Student.DoesNotExist:
            return Response({"error": "Student profile not found."}, status=404)

        timetable = StudentTimetable.objects.select_related('course').filter(
            level=student.level,
            group=student.group
        )

        serializer = StudentTimetableSerializer(timetable, many=True)
        return Response(serializer.data)
