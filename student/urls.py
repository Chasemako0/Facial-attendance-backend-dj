from django.urls import path
from .views import StudentSignupView, StudentAttendanceHistoryView, CompleteAttendanceView, UpdateStudentDetailsView, \
    StudentMeView, ChangePasswordView, AllPenaltiesForLecturerView, StudentPenaltiesView, StudentDetailView

urlpatterns = [
    path('signup/', StudentSignupView.as_view(), name='student-signup'),
    path('me/', StudentMeView.as_view(), name='student-me'),
    path('me/history/', StudentAttendanceHistoryView.as_view(), name='student-history'),
    path("me/attendance-status/", CompleteAttendanceView.as_view(), name="student-attendance-status"),
    path('me/update/', UpdateStudentDetailsView.as_view(), name='update-student'),
    path('me/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('penalties/', AllPenaltiesForLecturerView.as_view(), name='penalty-list'),
    path("<str:student_id>/penalties/", StudentPenaltiesView.as_view(), name="student-penalties"),
    path('<str:student_id>/', StudentDetailView.as_view()),
]
