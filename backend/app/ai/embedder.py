from functools import lru_cache
import hashlib
import logging
import math
import os
import re

import numpy as np

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9+#.]{2,}")
_FALLBACK_DIM = 384


@lru_cache(maxsize=1)
def _load_sentence_transformer():
    settings = get_settings()
    if os.getenv("INTELLIHIRE_OFFLINE_EMBEDDER") == "1":
        return None
    try:
        from sentence_transformers import SentenceTransformer

        try:
            return SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=True)
        except Exception:
            return SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=False)
    except Exception as exc:
        logger.warning(
            "SentenceTransformer '%s' unavailable (%s); using deterministic hash-embedding fallback.",
            settings.EMBEDDING_MODEL,
            exc,
        )
        return None


def _hash_fallback_embedding(text: str, dim: int = _FALLBACK_DIM) -> list[float]:
    vec = np.zeros(dim, dtype=np.float32)
    tokens = _TOKEN_RE.findall(text.lower())
    if not tokens:
        return vec.tolist()

    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return vec.tolist()


def compute_embedding(text: str) -> list[float]:
    cleaned = (text or "").strip()
    if not cleaned:
        return [0.0] * _FALLBACK_DIM

    model = _load_sentence_transformer()
    if model is not None:
        try:
            embedding = model.encode(cleaned[:6000], normalize_embeddings=True)
            return [float(x) for x in embedding.tolist()]
        except Exception as exc:
            logger.warning("SentenceTransformer encode failed (%s); using fallback embedding.", exc)

    return _hash_fallback_embedding(cleaned)


def cosine_similarity(vec_a: list[float] | None, vec_b: list[float] | None) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0

    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0 or math.isnan(denom):
        return 0.0

    sim = float(np.dot(a, b) / denom)
    return max(0.0, min(1.0, sim))
