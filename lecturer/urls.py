from django.urls import path
from .views import LecturerChangePasswordView, edit_lecturer_details, get_lecturer_profile

urlpatterns = [
    path('me/', get_lecturer_profile, name='lecturer-me'),
    path('me/change-password/', LecturerChangePasswordView.as_view(), name='change-lecturer-password'),
    path('me/edit-details/', edit_lecturer_details, name='edit-lecturer-details'),
]
