# authentication/models.py

from django.db import models
from student.models import Student, FaceImage
import json


# authentication/models.py

class FaceEmbedding(models.Model):
    """Stores multiple face embeddings per student (one per image)."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE,related_name="embeddings")
    embedding = models.TextField(help_text="JSON-encoded face embedding vector")
    image = models.ForeignKey(FaceImage, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_embedding_array(self) -> list:
        return json.loads(self.embedding)

    def __str__(self):
        return f"Embedding for {self.student.index_number} ({self.image})"
