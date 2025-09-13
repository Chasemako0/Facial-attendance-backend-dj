from django.urls import path
from .views import CreateSessionView, end_session, LeaveSessionView, LocationCheckView, AttendanceLogView, \
    SessionHistoryView, LecturerAnalyticsView, EndSessionAndEmailPDFView
from .views import EnterSessionView
from .views import ViewSessionDetails

urlpatterns = [
    path('create/', CreateSessionView.as_view(), name='create-session'),
    path('enter/', EnterSessionView.as_view(), name='enter-session'),
    path('<int:session_id>/', ViewSessionDetails.as_view(), name='session-details'),
    path('<int:session_id>/end/', end_session, name='end-session'),
    path("sessions/<int:pk>/end/", EndSessionAndEmailPDFView.as_view(), name="end-session"),
    path('<int:session_id>/leave/', LeaveSessionView.as_view(), name='leave-session'),
    path('<int:session_id>/check-location/', LocationCheckView.as_view(), name='check-location'),
    path('logs/', AttendanceLogView.as_view(), name='attendance-logs'),
    path("history/", SessionHistoryView.as_view(), name="session-history"),
    path("analytics/", LecturerAnalyticsView.as_view(), name="lecturer-analytics"),
]
