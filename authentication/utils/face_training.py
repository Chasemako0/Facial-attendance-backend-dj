"""
Optimized module for extracting and training facial embeddings using DeepFace.
Embeddings are stored per image for robust verification.
Executor type is selected based on runtime context (thread-safe for admin).
"""

import os
import json
import numpy as np
from typing import List, Optional
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, Executor
from deepface import DeepFace
from django.conf import settings
from student.models import Student, FaceImage
from authentication.models import FaceEmbedding
import logging
import sys

logger = logging.getLogger(__name__)


def _choose_executor(max_workers: int) -> Executor:
    """
    Chooses the safest executor based on context.

    - Admin/WSGI/Django dev server => ThreadPoolExecutor
    - CLI scripts => ProcessPoolExecutor

    Args:
        max_workers (int): Number of workers to use.

    Returns:
        Executor: Suitable executor instance.
    """
    # Use thread pool if we're in Django runserver/admin context
    if "runserver" in sys.argv or "uwsgi" in sys.argv or "gunicorn" in sys.argv:
        logger.info("⚙️ Using ThreadPoolExecutor for safe web execution")
        return ThreadPoolExecutor(max_workers=max_workers)
    else:
        logger.info("⚙️ Using ProcessPoolExecutor for high-performance CLI execution")
        return ProcessPoolExecutor(max_workers=max_workers)


def extract_embedding(img_path: str) -> Optional[List[float]]:
    """
    Extract face embedding using DeepFace.

    Args:
        img_path (str): Path to the face image.

    Returns:
        Optional[List[float]]: The embedding vector, or None on failure.
    """
    try:
        logger.info(f"🔍 Extracting embedding for image: {img_path}")
        results = DeepFace.represent(
            img_path=img_path,
            model_name="Facenet",
            enforce_detection=False
        )
        if results:
            logger.info(f"✅ Embedding extracted from: {img_path}")
            return results[0]["embedding"]
    except Exception as e:
        logger.exception("❌ Failed to extract embedding from %s: %s", img_path, str(e))
    return None


def train_face_embedding_for_student(student: Student, max_workers: int = 1, use_parallel: bool = True) -> None:
    """
    Train embeddings for a student's images.

    Args:
        student (Student): Student object.
        max_workers (int): Workers for parallel execution.
        use_parallel (bool): If False, runs sequentially (safe for Django Admin).
    """
    images: List[FaceImage] = list(student.photos.all())
    if not images:
        logger.warning("⚠️ No images found for student %s", student.index_number)
        return

    FaceEmbedding.objects.filter(student=student).delete()

    image_paths, valid_images = [], []
    for face_img in images:
        img_path = os.path.join(settings.MEDIA_ROOT, face_img.image.name)
        if os.path.exists(img_path):
            image_paths.append(img_path)
            valid_images.append(face_img)
        else:
            logger.warning("🧨 Image not found: %s", img_path)

    if use_parallel:
        with _choose_executor(max_workers=max_workers) as executor:
            results = list(executor.map(extract_embedding, image_paths))
    else:
        results = [extract_embedding(p) for p in image_paths]

    for face_img, embedding in zip(valid_images, results):
        if embedding:
            FaceEmbedding.objects.create(
                student=student,
                embedding=json.dumps(embedding),
                image=face_img
            )
            logger.info("✅ Embedded image saved: %s", face_img.image.name)


def train_face_embeddings(max_workers: int = 2, use_parallel: bool = True) -> None:
    logger.info("🔁 Starting face training...")

    students = Student.objects.prefetch_related('photos').all()
    if not students.exists():
        logger.warning("⚠️ No students found.")
        return

    for student in students:
        logger.info("🔨 Training for student: %s", student.index_number)
        train_face_embedding_for_student(student, max_workers=max_workers, use_parallel=use_parallel)

    logger.info("🎉 Face training complete.")
