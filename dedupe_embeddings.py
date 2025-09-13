# scripts/dedupe_embeddings.py
from authentication.models import FaceEmbedding
from student.models import Student

for student in Student.objects.all():
    embeddings = FaceEmbedding.objects.filter(student=student)
    if embeddings.count() > 1:
        print(f"🧹 Deleting extra embeddings for {student.index_number}")
        embeddings.exclude(id=embeddings.first().id).delete()
