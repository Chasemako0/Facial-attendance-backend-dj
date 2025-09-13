"""
Utility module for verifying a given image against stored face embeddings.
Supports cosine similarity and includes detailed logging for analysis.
"""

import json
import numpy as np
from scipy.spatial.distance import cosine
from typing import Optional, Tuple
from deepface import DeepFace
from authentication.models import FaceEmbedding
from student.models import Student
import logging

logger = logging.getLogger(__name__)

def compute_cosine_similarity(embedding1: np.ndarray, embedding2: np.ndarray) -> float:
    """
      Compute cosine similarity between two vectors.

    Args:
        embedding1 (np.ndarray): First vector.
        embedding2 (np.ndarray): Second vector.

    Returns:
        float: Cosine similarity score (0 = identical, 1 = orthogonal).
    """
    return cosine(embedding1, embedding2)


def verify_face(
    image_path: str,
    student: Student,
    threshold: float = 0.5,
    return_score: bool = False
) -> bool | Tuple[bool, float]:
    """
    Verifies a student's identity based on a face image.

    Args:
        image_path (str): Path to the image.
        student (Student): The student to match against.
        threshold (float): Similarity threshold (lower = more strict).
        return_score (bool): If True, also returns the best similarity score.

    Returns:
        bool | (bool, float): Match result, optionally with score.
    """
    try:
        result = DeepFace.represent(
            img_path=image_path,
            model_name="Facenet",
            enforce_detection=True  # Ensure real face
        )
        input_embedding = np.array(result[0]["embedding"])
        logger.debug("✅ Live embedding generated for verification")
    except Exception as e:
        logger.warning("❌ Failed to generate embedding from image %s: %s", image_path, e)
        return (False, 1.0) if return_score else False

    embeddings = FaceEmbedding.objects.filter(student=student)
    if not embeddings.exists():
        logger.warning("⚠️ No stored embeddings found for student: %s", student.index_number)
        return (False, 1.0) if return_score else False

    best_score = 1.0  # cosine distance max

    for entry in embeddings:
        stored_embedding = np.array(json.loads(entry.embedding))
        similarity = compute_cosine_similarity(input_embedding, stored_embedding)
        logger.debug("ℹ️ Cosine distance to %s: %.4f", entry.image.name, similarity)

        if similarity < best_score:
            best_score = similarity

        if similarity < threshold:
            logger.info("✅ Match found for student %s (score=%.4f)", student.index_number, similarity)
            return (True, best_score) if return_score else True

    logger.info("❌ No match for student %s (best score=%.4f)", student.index_number, best_score)
    return (False, best_score) if return_score else False
