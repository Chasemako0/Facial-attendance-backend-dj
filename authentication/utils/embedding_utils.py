# utils/embedding_utils.py
from authentication.models import FaceEmbedding
from student.models import Student

def dedupe_embeddings():
    for student in Student.objects.all():
        embeddings = FaceEmbedding.objects.filter(student=student)
        if embeddings.count() > 1:
            embeddings.exclude(id=embeddings.first().id).delete()
