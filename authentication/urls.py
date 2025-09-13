from django.urls import path
from .views import LoginView, VerifyFaceView

urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path("verify-face/", VerifyFaceView.as_view(), name='verify-face'),


]
