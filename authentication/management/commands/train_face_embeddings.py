# authentication/management/commands/train_face_embeddings.py

from django.core.management.base import BaseCommand
from authentication.utils.face_training import train_face_embeddings
from django.utils.timezone import now
import multiprocessing

class Command(BaseCommand):
    help = "Train and store face embeddings from media/faces/."

    def add_arguments(self, parser):
        parser.add_argument(
            "--workers",
            type=int,
            default=multiprocessing.cpu_count(),
            help="Number of parallel workers (default: number of CPU cores)",
        )

    def handle(self, *args, **options):
        workers = options["workers"]
        self.stdout.write(self.style.NOTICE(f"📦 Starting face training with {workers} workers..."))

        try:
            start_time = now()
            train_face_embeddings(max_workers=workers)
            duration = (now() - start_time).total_seconds()
            self.stdout.write(self.style.SUCCESS(f"✅ Training complete in {duration:.2f} seconds."))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ Training failed: {e}"))
