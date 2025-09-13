from django.core.management.base import BaseCommand
from authentication.models import FaceEmbedding
from student.models import Student

class Command(BaseCommand):
    help = "Remove duplicate embeddings per student"

    def handle(self, *args, **kwargs):
        for student in Student.objects.all():
            embeddings = FaceEmbedding.objects.filter(student=student)
            if embeddings.count() > 1:
                self.stdout.write(f"🧹 Deleting extra embeddings for {student.index_number}")
                embeddings.exclude(id=embeddings.first().id).delete()
