import os

from django.conf import settings
from rest_framework import serializers
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from rest_framework.exceptions import ValidationError
from .models import Student, FaceImage
from authentication.utils.face_training import train_face_embedding_for_student
from attendance.models import StudentAttendance
import base64
from rest_framework import serializers
from attendance.models import AttendancePenalty
import logging
from django.db import transaction

logger = logging.getLogger(__name__)


class FaceImageSerializer(serializers.ModelSerializer):
    """
    Serializer for uploading student face images.
    """
    class Meta:
        model = FaceImage
        fields = ['image']



class StudentSignupSerializer(serializers.Serializer):
    """
    Serializer for registering a student with base64 photos stored to disk.
    """
    name = serializers.CharField()
    email = serializers.EmailField()
    index_number = serializers.CharField()
    faculty = serializers.CharField()
    programme = serializers.CharField()
    level = serializers.IntegerField()
    gender = serializers.CharField()
    group = serializers.CharField()
    password = serializers.CharField(write_only=True)
    photos = serializers.ListField(
        child=serializers.CharField(), write_only=True
    )

    def create(self, validated_data):
        photos_data = validated_data.pop("photos")
        password = validated_data.pop("password")
        name = validated_data.pop("name")
        email = validated_data.pop("email")
        index_number = validated_data["index_number"]

        if User.objects.filter(username=index_number).exists():
            raise ValidationError({"index_number": "A user with this index number already exists."})

        first_name = name.split()[0]
        last_name = " ".join(name.split()[1:]) if len(name.split()) > 1 else ""

        try:
            # Create User
            user = User.objects.create_user(
                username=index_number,
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=password
            )

            # Create Student profile
            student = Student.objects.create(user=user, **validated_data)

            # Save photos to disk under media/faces/index_number/
            self._save_face_images(index_number, photos_data)
            train_face_embedding_for_student(student)
            return student

        except Exception as e:
            logger.exception("Student creation failed: %s", e)
            raise ValidationError({"error": "An error occurred during registration."})

    def _save_face_images(self, index_number: str, photos_data: list):
        """
        Saves base64 photos to disk under /media/faces/{index_number}/,
        and creates corresponding FaceImage instances.
        """
        student_dir = os.path.join(settings.MEDIA_ROOT, "faces", index_number)
        os.makedirs(student_dir, exist_ok=True)

        student = Student.objects.get(index_number=index_number)  # Get student to link FaceImage

        for i, photo_data in enumerate(photos_data, start=1):
            try:
                header, base64_data = photo_data.split(";base64,")
                file_ext = header.split("/")[-1]
                file_name = f"{index_number}_{i}.{file_ext}"
                file_path = os.path.join(student_dir, file_name)

                # Save the file to disk
                with open(file_path, "wb") as f:
                    f.write(base64.b64decode(base64_data))
                logger.info("Saved face image: %s", file_path)

                # Save the image path to the database as a FaceImage
                relative_path = os.path.join("faces", index_number, file_name)
                FaceImage.objects.create(student=student, image=relative_path)

            except Exception as e:
                logger.warning("Failed to save face image %d for %s: %s", i, index_number, e)
                raise ValidationError({"photos": f"Error saving image {i}: {e}"})

    # def _save_face_images(self, index_number: str, photos_data: list):
    #     """
    #     Saves base64 photos to disk under /media/faces/{index_number}/.
    #     """
    #     student_dir = os.path.join(settings.MEDIA_ROOT, "faces", index_number)
    #     os.makedirs(student_dir, exist_ok=True)
    #
    #     for i, photo_data in enumerate(photos_data, start=1):
    #         try:
    #             header, base64_data = photo_data.split(";base64,")
    #             file_ext = header.split("/")[-1]
    #             file_name = f"{index_number}_{i}.{file_ext}"
    #             file_path = os.path.join(student_dir, file_name)
    #
    #             with open(file_path, "wb") as f:
    #                 f.write(base64.b64decode(base64_data))
    #             logger.info("Saved face image: %s", file_path)
    #
    #         except Exception as e:
    #             logger.warning("Failed to save face image %d for %s: %s", i, index_number, e)
    #             raise ValidationError({"photos": f"Error saving image {i}: {e}"})



class StudentInfoSerializer(serializers.ModelSerializer):
    """
    Serializer for basic student info used in student detail view.
    """
    name = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = ['index_number', 'programme', 'group', 'level', 'gender', 'name', 'email']

    def get_name(self, obj):
        return obj.user.get_full_name()

    def get_email(self, obj):
        return obj.user.email



class AttendanceSerializer(serializers.ModelSerializer):
    """
    Serializer for displaying student's attendance entries.
    """
    course = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    date = serializers.SerializerMethodField()
    time = serializers.SerializerMethodField()

    class Meta:
        model = StudentAttendance
        fields = ["id", "course", "status", "date", "time"]

    def get_course(self, obj):
        try:
            return obj.session.course.name
        except AttributeError:
            return "Unknown Course"

    def get_status(self, obj):
        return "Present"  # These entries are records of students who attended.

    def get_date(self, obj):
        return obj.joined_at.strftime("%A, %d %B %Y")  # e.g. Friday, 25 July 2025

    def get_time(self, obj):
        return obj.joined_at.strftime("%I:%M %p")  # e.g. 09:15 PM

    # def get_date(self, obj):
    #     return obj.joined_at.strftime("%Y-%m-%d") if obj.joined_at else None
    #
    # def get_time(self, obj):
    #     return obj.joined_at.strftime("%H:%M:%S") if obj.joined_at else None


class AttendanceStatusSerializer(serializers.Serializer):
    """
    Generic serializer for showing a student's attendance status per session.
    """
    session_id = serializers.IntegerField()
    course = serializers.CharField()
    date = serializers.DateField()
    time = serializers.TimeField()
    status = serializers.CharField()


class StudentUpdateSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(write_only=True)
    email = serializers.EmailField(source='user.email')

    class Meta:
        model = Student
        fields = ['full_name', 'email', 'group', 'programme']  # programme ~ department

    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', {})
        full_name = validated_data.pop('full_name', '')

        # Update name
        if full_name:
            names = full_name.strip().split()
            instance.user.first_name = names[0]
            instance.user.last_name = ' '.join(names[1:]) if len(names) > 1 else ''
        # Update email
        if 'email' in user_data:
            instance.user.email = user_data['email']

        instance.user.save()

        # Update student fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        return instance






class StudentPasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = self.context['request'].user
        if not user.check_password(data['current_password']):
            raise serializers.ValidationError({"current_password": "Incorrect current password."})
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "New passwords do not match."})
        return data



class PenaltyListSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='student.user.get_full_name')
    index_number = serializers.CharField(source='student.index_number')
    level = serializers.CharField(source='student.level')
    group = serializers.CharField(source='student.group')
    course = serializers.CharField(source='course.name')

    class Meta:
        model = AttendancePenalty
        fields = ['name', 'index_number', 'level', 'group', 'course', 'missed_count', 'is_blocked']
