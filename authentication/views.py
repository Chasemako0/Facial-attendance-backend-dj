from django.contrib.auth import authenticate, user_logged_in, login
from django.contrib.auth.models import User
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from dedupe_embeddings import student
from django.core.mail import send_mail
from django.conf import settings
from .models import Student, FaceEmbedding
from PIL import Image
import base64
import numpy as np
from io import BytesIO
from deepface import DeepFace
from sklearn.metrics.pairwise import cosine_similarity
import logging

logger = logging.getLogger(__name__)



class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data
        user = None

        try:
            if 'username' in data:  # Student login
                username = data.get('username')
                password = data.get('password')
                user = authenticate(request, username=username, password=password)
            else:  # Lecturer login
                email = data.get('email')
                password = data.get('password')
                try:
                    u = User.objects.get(email=email)
                    user = authenticate(request, username=u.username, password=password)
                except User.DoesNotExist:
                    user = None

            if user is not None:
                token, _ = Token.objects.get_or_create(user=user)

                # Trigger login signal manually
                user_logged_in.send(sender=user.__class__, request=request, user=user)

                student_obj = getattr(user, 'student', None)
                lecturer = getattr(user, 'lecturer', None)

                # 📧 Send email notification for lecturer login
                if lecturer:
                    try:
                        send_mail(
                            subject="Login Notification",
                            message=f"Hello {user.first_name},\n\nYou just logged in successfully to the attendance system.",
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            recipient_list=[user.email],
                            fail_silently=False,
                        )
                    except Exception as mail_error:
                        logger.warning(f"Failed to send login email to {user.email}: {mail_error}")

                return Response({
                    "message": "Login successful",
                    "token": token.key,
                    "username": user.username,
                    "email": user.email,
                    "full_name": f"{user.first_name} {user.last_name}",
                    "is_student": bool(student_obj),
                    "group": student_obj.group if student_obj else None,
                    "is_lecturer": bool(lecturer),
                    "course": str(lecturer.course) if lecturer and lecturer.course else None,
                    "department": lecturer.department if lecturer else None,
                }, status=status.HTTP_200_OK)

            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        except Exception as e:
            logger.exception("Login error: %s", str(e))
            return Response({"error": "Server error"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# class LoginView(APIView):
#     permission_classes = [AllowAny]
#
#     def post(self, request):
#         data = request.data
#         user = None
#
#         try:
#             if 'username' in data:  # Student login
#                 username = data.get('username')
#                 password = data.get('password')
#                 user = authenticate(request, username=username, password=password)
#             else:  # Lecturer login
#                 email = data.get('email')
#                 password = data.get('password')
#                 try:
#                     u = User.objects.get(email=email)
#                     user = authenticate(request, username=u.username, password=password)
#                 except User.DoesNotExist:
#                     user = None
#
#             if user is not None:
#                 token, _ = Token.objects.get_or_create(user=user)
#
#                 # Trigger login signal manually
#                 user_logged_in.send(sender=user.__class__, request=request, user=user)
#
#                 student_obj = getattr(user, 'student', None)
#                 lecturer = getattr(user, 'lecturer', None)
#
#                 return Response({
#                     "message": "Login successful",
#                     "token": token.key,
#                     "username": user.username,
#                     "email": user.email,
#                     "full_name": f"{user.first_name} {user.last_name}",
#                     "is_student": bool(student_obj),
#                     "group": student_obj.group if student_obj else None,
#                     "is_lecturer": bool(lecturer),
#                     "course": str(lecturer.course) if lecturer and lecturer.course else None,
#                     "department": lecturer.department if lecturer else None,
#                 }, status=status.HTTP_200_OK)
#
#             return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)
#
#         except Exception as e:
#             logger.exception("Login error: %s", str(e))
#             return Response({"error": "Server error"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



# (VerifyFaceView)
class VerifyFaceView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            image_data = request.data.get("image")
            index_number = request.data.get("index_number")

            if not image_data or not index_number:
                return Response({"error": "Missing image or index_number"}, status=400)

            student = Student.objects.filter(index_number=index_number).first()
            if not student:
                return Response({"error": "Student not found"}, status=404)

            embeddings = student.embeddings.all()
            if not embeddings:
                return Response({"verified": False, "error": "No embeddings found"}, status=404)

            # Decode image
            try:
                img_str = image_data.split(",")[1]
                img_bytes = BytesIO(base64.b64decode(img_str))
                img = np.array(Image.open(img_bytes).convert("RGB"))
            except Exception:
                return Response({"error": "Invalid image format"}, status=400)

            # Generate live embedding
            try:
                analysis = DeepFace.represent(
                    img_path=img,
                    model_name="Facenet",
                    enforce_detection=True
                )
                live_embedding = analysis[0]["embedding"]
            except Exception:
                return Response({"verified": False, "error": "No face detected. Try again."}, status=400)

            # Compare with stored embeddings
            stored = [e.get_embedding_array() for e in embeddings]
            similarities = cosine_similarity([live_embedding], stored)[0]
            best_match = np.max(similarities)
            verified = best_match > 0.7  # Adjustable threshold

            return Response({
                "verified": verified,
                "score": round(float(best_match), 4)
            }, status=200)

        except Exception as e:
            logger.exception("🚨 Face verification error: %s", str(e))
            return Response({"error": "Internal server error"}, status=500)
