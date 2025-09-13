from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils.timezone import now
from rest_framework.decorators import api_view, permission_classes
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .serializers import SessionCreateSerializer,AttendanceLogSerializer
from .models import Session
from .models import AttendancePenalty
from lecturer.models import Lecturer
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from .utils import haversine
from .models import StudentAttendance
from student.models import Student
from datetime import timedelta
from django.utils import timezone
from django.core.mail import EmailMessage
import  logging

logger = logging.getLogger(__name__)

class CreateSessionView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            lecturer = request.user.lecturer
        except Lecturer.DoesNotExist:
            return Response({"error": "Only lecturers can create sessions."}, status=403)

        if not lecturer.course:
            return Response({"error": "This lecturer is not assigned a course."}, status=400)

        serializer = SessionCreateSerializer(data=request.data)
        if serializer.is_valid():
            session = serializer.save(lecturer=lecturer, course=lecturer.course)
            return Response(SessionCreateSerializer(session).data, status=201)

        logger.error(f"Session creation validation failed: {serializer.errors}")
        return Response(serializer.errors, status=400)


class EnterSessionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        meeting_id = request.data.get("meetingcode")
        passcode = request.data.get("passcode")
        group = request.data.get("group")
        location = request.data.get("location")  # format: "lat,lon"

        try:
            session = Session.objects.get(meeting_id=meeting_id, passcode=passcode)
        except Session.DoesNotExist:
            return Response({"error": "Invalid meeting ID or passcode."}, status=400)

        #  Check if session is expired or ended
        now = timezone.now()
        end_time = session.created_at + timedelta(minutes=session.duration)

        if not session.is_active or now > end_time:
            return Response(
                {"error": "This session has ended."}, status=403
            )

        try:
            student = request.user.student
        except AttributeError:
            return Response({"error": "Only students can enter sessions."}, status=403)

        # 🛑 Check if student is blocked from this course
        penalty = AttendancePenalty.objects.filter(
            student=student,
            course=session.course,
            is_blocked=True
        ).first()

        if penalty:
            return Response(
                {"error": "❌ You are blocked from attending this course due to repeated absences."},
                status=403 )

        if not location or "," not in location:
            return Response({"error": "Invalid location data."}, status=400)

        try:
            student_lat, student_lon = map(float, location.split(","))
            session_lat, session_lon = map(float, session.location.split(","))
        except ValueError:
            return Response({"error": "Location format must be 'lat,lon'."}, status=400)

        distance = haversine(student_lat, student_lon, session_lat, session_lon)

        if distance > 50:
            return Response(
                {"error": f"You are too far from the session location. Distance: {distance:.2f} m"},
                status=403
            )

        StudentAttendance.objects.get_or_create(session=session, student=student)

        return Response(
            {"message": "Location verified. Proceed to facial verification.", "session_id": session.id}
        )





class ViewSessionDetails(APIView):
    """
    API view to return details of a specific session including attendees and absentees count.
    """
    permission_classes = [IsAuthenticated]
    def get(self, request, session_id):
        try:
            session = Session.objects.select_related("course").get(pk=session_id)
        except Session.DoesNotExist:
            return Response({"error": "Session not found"}, status=status.HTTP_404_NOT_FOUND)

        joined_students = StudentAttendance.objects.filter(session=session).select_related("student__user")

        # Only students assigned to the course (ManyToMany relation)
        enrolled_students = session.course.students.all()
        joined_ids = set()
        attendees_data = []

        for record in joined_students:
            student = record.student
            attendees_data.append({
                "name": student.user.get_full_name(),
                "index_number": student.index_number,
                "programme": student.programme,
                "level": student.level,
                "group": student.group,
                "joined_at": record.joined_at,
            })
            joined_ids.add(student.id)

        attendees_count = len(joined_ids)
        absentees_count = enrolled_students.exclude(id__in=joined_ids).count()
        return Response({
            "session": {
                "id": session.id,
                "meeting_id": session.meeting_id,
                "venue": session.venue,
                "location": session.location,
                "duration": session.duration or 0,
                "created_at": session.created_at,
                "passcode": session.passcode,
                "course": str(session.course),
                "is_active": session.is_active,
            },
            "attendees": attendees_data,
            "attendees_count": attendees_count,
            "absentees_count": absentees_count
        }, status=status.HTTP_200_OK)


#
# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def end_session(request, session_id):
#     try:
#         session = Session.objects.get(id=session_id, lecturer=request.user.lecturer)
#         session.is_active = False
#         session.save()
#
#         all_students = Student.objects.all()
#         attendees = StudentAttendance.objects.filter(session=session).values_list('student_id', flat=True)
#
#         for student in all_students.exclude(id__in=attendees):
#             penalty, _ = AttendancePenalty.objects.get_or_create(
#                 student=student,
#                 course=session.course,
#             )
#             penalty.missed_count += 1
#             penalty.last_updated = timezone.now()
#             if penalty.missed_count >= 4:
#                 penalty.is_blocked = True
#             penalty.save()
#
#         return Response({"message": "Session ended and penalties updated."}, status=status.HTTP_200_OK)
#     except Session.DoesNotExist:
#         return Response({"error": "Session not found or not allowed."}, status=status.HTTP_404_NOT_FOUND)
#

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def end_session(request, session_id):
    try:
        session = Session.objects.get(id=session_id, lecturer=request.user.lecturer)
    except Session.DoesNotExist:
        return Response({"error": "Session not found or not allowed."}, status=status.HTTP_404_NOT_FOUND)

    # End the session
    session.is_active = False
    session.save()

    # Get all students in the course
    enrolled_students = session.course.students.all()

    # Get those who attended
    attendance_records = StudentAttendance.objects.filter(session=session).select_related("student__user")
    attendees = [record.student for record in attendance_records]
    attendee_ids = [student.id for student in attendees]

    # Get absentees
    absentees = enrolled_students.exclude(id__in=attendee_ids)

    penalized_students = []

    for student in absentees:
        penalty, _ = AttendancePenalty.objects.get_or_create(
            student=student,
            course=session.course,
        )
        penalty.missed_count += 1
        penalty.last_updated = timezone.now()
        if penalty.missed_count >= 4:
            penalty.is_blocked = True
        penalty.save()

        penalized_students.append({
            "name": student.user.get_full_name(),
            "index_number": student.index_number,
            "missed_count": penalty.missed_count,
            "is_blocked": penalty.is_blocked,
        })

    # Build response data
    attendee_data = [
        {
            "name": student.user.get_full_name(),
            "index_number": student.index_number,
            "programme": student.programme,
            "level": student.level,
            "group": student.group,
        }
        for student in attendees
    ]

    return Response({
        "message": "✅ Session ended and penalties updated.",
        "session": {
            "id": session.id,
            "course": str(session.course),
            "created_at": session.created_at,
            "venue": session.venue,
            "duration": session.duration,
        },
        "attendees_count": len(attendees),
        "absentees_count": absentees.count(),
        "attendees": attendee_data,
        "penalized_absentees": penalized_students
    }, status=status.HTTP_200_OK)

class LeaveSessionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        user = request.user
        try:
            student = user.student
            session = Session.objects.get(id=session_id)
        except (Student.DoesNotExist, Session.DoesNotExist):
            return Response({"error": "Invalid session or user."}, status=404)

        StudentAttendance.objects.filter(session=session, student=student).delete()
        return Response({"message": "Left session successfully."})


class LocationCheckView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        user = request.user
        location = request.data.get("location")

        try:
            student = user.student
            session = Session.objects.get(id=session_id)
        except (Student.DoesNotExist, Session.DoesNotExist):
            return Response({"error": "Invalid session or user."}, status=404)

        if not location:
            return Response({"error": "Location missing"}, status=400)

        try:
            lat1, lon1 = map(float, location.split(","))
            lat2, lon2 = map(float, session.location.split(","))
        except ValueError:
            return Response({"error": "Invalid coordinate format"}, status=400)

        from .utils import haversine
        distance = haversine(lat1, lon1, lat2, lon2)

        if distance > 50:
            StudentAttendance.objects.filter(session=session, student=student).delete()
            return Response({"error": "Too far from class"}, status=403)

        return Response({"message": "Still within session area."})


class AttendanceLogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        lecturer = getattr(request.user, 'lecturer', None)

        if not lecturer:
            return Response({"error": "Only lecturers can view logs."}, status=403)

        sessions = Session.objects.filter(lecturer=lecturer, is_active=False).order_by('-created_at')
        serializer = AttendanceLogSerializer(sessions, many=True)

        return Response(serializer.data)




class SessionHistoryView(APIView):
    """
    Returns all sessions (past and active) for the authenticated lecturer.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            lecturer = request.user.lecturer
        except Lecturer.DoesNotExist:
            logger.warning(f"User {request.user} attempted to access session history without lecturer profile.")
            return Response({"error": "Only lecturers can view session history."}, status=status.HTTP_403_FORBIDDEN)

        sessions = Session.objects.filter(lecturer=lecturer).order_by("-created_at")

        data = [
            {
                "id": s.id,
                "course": str(s.course),
                "venue": s.venue,
                "created_at": s.created_at,
                "duration": s.duration,
                "is_active": s.is_active,
            }
            for s in sessions
        ]

        return Response(data, status=status.HTTP_200_OK)




class LecturerAnalyticsView(APIView):
    """
    Returns weekly and overall attendance analytics for the authenticated lecturer.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not hasattr(request.user, 'lecturer'):
            return Response({"error": "Only lecturers can access analytics."}, status=status.HTTP_403_FORBIDDEN)

        lecturer = request.user.lecturer
        start_date = now().date() - timedelta(days=6)

        sessions = Session.objects.filter(lecturer=lecturer, created_at__date__gte=start_date)
        attendance = StudentAttendance.objects.filter(session__in=sessions)

        daily_summary = (
            attendance
            .annotate(day=TruncDate('joined_at'))
            .values('day')
            .annotate(present=Count('id'))
            .order_by('day')
        )

        attendance_data = []
        for i in range(7):
            day = (start_date + timedelta(days=i))
            day_summary = next((x for x in daily_summary if x["day"] == day), None)
            present = day_summary["present"] if day_summary else 0

            # Count distinct students in sessions that day
            session_ids = sessions.filter(created_at__date=day).values_list('id', flat=True)
            total_students = StudentAttendance.objects.filter(session_id__in=session_ids).values('student').distinct().count()
            absent = max(total_students - present, 0)

            attendance_data.append({
                "date": day.strftime("%a"),
                "Present": present,
                "Absent": absent
            })

        total_present = attendance.count()
        all_session_ids = sessions.values_list('id', flat=True)
        total_students = StudentAttendance.objects.filter(session_id__in=all_session_ids).values('student').distinct().count()
        total_absent = max(total_students - total_present, 0)

        summary_data = [
            {"name": "Present", "value": total_present},
            {"name": "Absent", "value": total_absent}
        ]

        return Response({
            "weekly_data": attendance_data,
            "summary_data": summary_data
        }, status=status.HTTP_200_OK)




class EndSessionAndEmailPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        session = Session.objects.filter(pk=pk).first()
        if not session:
            return Response({'error': 'Session not found.'}, status=404)

        uploaded_pdf = request.FILES.get("pdf")
        if not uploaded_pdf:
            return Response({'error': 'No PDF uploaded.'}, status=400)

        # Optional: store or process session.end here

        # Send PDF via email
        email = EmailMessage(
            subject=f"Attendance Report for Session {session.id}",
            body="Attached is the attendance report.",
            from_email="yourapp@example.com",
            to=[request.user.email],
        )
        email.attach(uploaded_pdf.name, uploaded_pdf.read(), "application/pdf")
        email.send()

        return Response({"message": "Session ended and PDF emailed successfully."})