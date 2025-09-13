from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from attendance.models import StudentAttendance, Session, AttendancePenalty
import logging
from student.models import Student
from .serializers import PenaltyListSerializer, StudentInfoSerializer
from .serializers import (
    StudentSignupSerializer,
    AttendanceSerializer,
    AttendanceStatusSerializer, StudentUpdateSerializer
)

logger = logging.getLogger(__name__)

class StudentSignupView(APIView):
    """
    API view to handle student registration with validation and error handling.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = StudentSignupSerializer(data=request.data)
        if serializer.is_valid():
            try:
                with transaction.atomic():
                    serializer.save()
                return Response({
                    "success": True,
                    "message": "Student registered successfully."
                }, status=status.HTTP_201_CREATED)

            except Exception as e:
                logger.exception("Student signup failed: %s", str(e))
                return Response({
                    "success": False,
                    "error": "Internal server error. Please try again later."
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({
            "success": False,
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class StudentDetailView(APIView):
    """
    Returns a student's basic profile by index number.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, student_id):
        try:
            student = Student.objects.select_related('user').get(index_number=student_id)
        except Student.DoesNotExist:
            return Response({'error': 'Student not found.'}, status=404)

        serializer = StudentInfoSerializer(student)
        return Response(serializer.data, status=200)


class StudentAttendanceHistoryView(APIView):
    """
    View to retrieve the history of sessions a student attended.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if not hasattr(user, "student"):
            return Response({"error": "You are not a student."}, status=status.HTTP_403_FORBIDDEN)

        student = user.student
        history = StudentAttendance.objects.filter(student=student).order_by("-joined_at")

        formatted_data = []
        for record in history:
            session = record.session
            created_at = session.created_at

            formatted_data.append({
                "course": session.course.title,
                "lecturer": session.lecturer.user.get_full_name(),
                "meeting_id": session.meeting_id,
                "venue": session.venue,
                "location": session.location,
                "date": created_at.date() if created_at else None,
                "time": created_at.time() if created_at else None,
                "joined_at": record.joined_at,
            })

        return Response(formatted_data, status=status.HTTP_200_OK)


class CompleteAttendanceView(APIView):
    """
    View to return all sessions and whether a student attended or not.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if not hasattr(user, "student"):
            return Response({"error": "You are not a student."}, status=status.HTTP_403_FORBIDDEN)

        student = user.student

        # Fetch all sessions, and get the set of session IDs attended by this student
        sessions = Session.objects.select_related('course').all()
        attended_session_ids = set(
            StudentAttendance.objects.filter(student=student)
            .values_list("session_id", flat=True)
        )

        result = []
        for session in sessions:
            result.append({
                "session_id": session.id,
                "course": getattr(session.course, "name", "Unknown Course"),
                "date": session.created_at.date() if session.created_at else None,
                "time": session.created_at.time() if session.created_at else None,
                "duration": session.duration() if callable(session.duration) else session.duration,
                "status": "Present" if session.id in attended_session_ids else "Absent",
            })

        serializer = AttendanceStatusSerializer(result, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UpdateStudentDetailsView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        if not hasattr(request.user, 'student'):
            return Response({"error": "You are not a student."}, status=403)

        student = request.user.student
        serializer = StudentUpdateSerializer(student, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Student details updated successfully."})
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class StudentMeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not hasattr(user, "student"):
            return Response({"error": "Not a student."}, status=403)

        student = user.student
        return Response({
            "full_name": f"{user.first_name} {user.last_name}",
            "email": user.email,
            "index_number": user.username,
            "programme": student.programme,
            "group": student.group,
        })


class ChangePasswordView(APIView):
    """
    Allows an authenticated student to change their password.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        data = request.data

        current_password = data.get("current_password")
        new_password = data.get("new_password")
        confirm_password = data.get("confirm_password")

        if not user.check_password(current_password):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)

        if new_password != confirm_password:
            return Response({"detail": "New passwords do not match."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save()

        return Response({"detail": "Password changed successfully."}, status=status.HTTP_200_OK)



class AllPenaltiesForLecturerView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            lecturer = request.user.lecturer
        except AttributeError:
            return Response({"error": "Only lecturers can view all penalties."}, status=403)

        if not lecturer.course:
            return Response({"error": "Lecturer is not assigned to a course."}, status=404)

        penalties = AttendancePenalty.objects.filter(course=lecturer.course).select_related("student__user")
        data = PenaltyListSerializer(penalties, many=True).data
        return Response(data, status=200)

# individual view of student
class StudentPenaltiesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, student_id):
        try:
            student = Student.objects.get(index_number=student_id)
        except Student.DoesNotExist:
            return Response({"error": "Student not found."}, status=404)

        penalties = AttendancePenalty.objects.filter(student=student).select_related("course")
        serializer = PenaltyListSerializer(penalties, many=True)
        return Response(serializer.data, status=200)