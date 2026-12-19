"""Semantic text comparison.

Default engine: TF-IDF style cosine similarity (scikit-learn, works offline).
Optional engine: Sentence-BERT (`pip install sentence-transformers`) which understands
related wording. Select with env SEMANTIC_BACKEND=auto|tfidf|sbert.

Similarity alone never proves a skill: it is only one weighted component of the score.
"""
from __future__ import annotations

import logging
import os
import re

log = logging.getLogger("hireflow.semantic")
_PLACEHOLDER = re.compile(r"\[(?:email|phone|link|name)\]")


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


class SemanticEngine:
    def __init__(self) -> None:
        self.mode = os.getenv("SEMANTIC_BACKEND", "auto").lower()
        self.name = "tfidf"
        self._model = None
        self._loaded = False

    def warm(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        if self.mode == "tfidf":
            return
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
            self._model = SentenceTransformer(os.getenv("SBERT_MODEL", "all-MiniLM-L6-v2"))
            self.name = "sbert"
        except Exception as exc:  # not installed, offline, etc.
            log.warning("Sentence-BERT unavailable (%s); using TF-IDF similarity.", exc)

    # ---------------------------------------------------------------- scoring
    def score(self, resume_text: str, reference_text: str) -> dict:
        self.warm()
        a = _PLACEHOLDER.sub(" ", resume_text)
        b = reference_text
        if not a.strip() or not b.strip():
            return {"raw": 0.0, "value": 0.0, "engine": self.name}
        try:
            if self._model is not None:
                raw = self._sbert(a, b)
                value = _clamp((raw - 0.15) / 0.50)
            else:
                raw, n_ref = self._tfidf(a, b)
                # raw cosine falls as the reference text gets longer (more unmatched terms),
                # so the "full marks" level shrinks with reference length. This is a
                # calibration heuristic tuned on sample resumes (see README).
                hi = max(0.18, min(0.36, 0.36 - 0.0012 * n_ref))
                value = _clamp((raw - 0.03) / (hi - 0.03))
        except Exception as exc:
            log.warning("Semantic scoring failed: %s", exc)
            return {"raw": 0.0, "value": 0.0, "engine": self.name}
        return {"raw": round(float(raw), 4), "value": round(value, 4), "engine": self.name}

    @staticmethod
    def _tfidf(a: str, b: str) -> tuple[float, int]:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vec = TfidfVectorizer(use_idf=False, sublinear_tf=True, stop_words="english",
                              ngram_range=(1, 2))
        try:
            X = vec.fit_transform([a, b])
        except ValueError:  # empty vocabulary
            return 0.0, 0
        n_ref = len(re.findall(r"\w+", b))
        return float(cosine_similarity(X[0], X[1])[0, 0]), n_ref

    def _sbert(self, a: str, b: str) -> float:
        words = a.split()
        chunks = [" ".join(words[i:i + 60]) for i in range(0, len(words), 60)] or [a]
        emb = self._model.encode(chunks + [b], normalize_embeddings=True)
        sims = sorted((float(emb[i] @ emb[-1]) for i in range(len(chunks))), reverse=True)[:3]
        return sum(sims) / len(sims)


engine = SemanticEngine()
