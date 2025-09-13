from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes

from .serializers import LecturerSerializer
from .models import Lecturer

class LecturerChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        data = request.data

        if not user.check_password(data.get("current_password")):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)

        if data.get("new_password") != data.get("confirm_password"):
            return Response({"detail": "New passwords do not match."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(data.get("new_password"))
        user.save()

        return Response({"detail": "Password changed successfully."}, status=status.HTTP_200_OK)

@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def edit_lecturer_details(request):
    try:
        lecturer = request.user.lecturer
    except AttributeError:
        return Response({"detail": "Lecturer profile not found."}, status=404)

    serializer = LecturerSerializer(lecturer, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=200)
    return Response(serializer.errors, status=400)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_lecturer_profile(request):
    try:
        lecturer = request.user.lecturer  # Assuming OneToOneField
        serializer = LecturerSerializer(lecturer)
        return Response(serializer.data)
    except AttributeError:
        return Response({"detail": "Lecturer profile not found."}, status=404)