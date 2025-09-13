# student/models.py

from django.db import models
from django.contrib.auth.models import User

class Student(models.Model):
    """Represents a student linked to a Django User account."""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    index_number = models.CharField(max_length=20, unique=True)
    faculty = models.CharField(max_length=100)
    programme = models.CharField(max_length=100)
    level = models.IntegerField()
    gender = models.CharField(max_length=10)
    # phone = models.CharField(max_length=20, blank=True, null=True)
    group = models.CharField(max_length=20, default='A')

    def __str__(self):
        return f"{self.user.username} ({self.index_number})"

def student_face_upload_path(instance: "FaceImage", filename: str) -> str:
    """Path for saving uploaded face images."""
    index_number = instance.student.index_number
    count = FaceImage.objects.filter(student=instance.student).count() + 1
    return f"faces/{index_number}/{index_number}_{count}.jpg"

class FaceImage(models.Model):
    """Stores uploaded face image for a student."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to=student_face_upload_path)

    def __str__(self):
        return f"Photo of {self.student.index_number}"
