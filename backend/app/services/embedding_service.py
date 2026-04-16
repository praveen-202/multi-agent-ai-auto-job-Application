"""
EmbeddingService — generates sentence embeddings and performs semantic similarity
search against stored form Q&A pairs using pgvector.

Model: all-MiniLM-L6-v2 (384-dim, ~80MB, CPU-friendly)
Loaded once at module level and reused across calls.
"""

from __future__ import annotations

import uuid

import structlog
from sqlalchemy import text

from app.models import db
from app.models.form_answer import FormAnswer

log = structlog.get_logger(__name__)

_MODEL_NAME = "all-MiniLM-L6-v2"
_model = None


def _get_model():
    """Lazy-load the sentence transformer model (loaded once per worker process)."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        log.info("embedding_model_loading", model=_MODEL_NAME)
        _model = SentenceTransformer(_MODEL_NAME)
        log.info("embedding_model_ready", model=_MODEL_NAME)
    return _model


class EmbeddingService:
    """
    Provides embedding generation and semantic Q&A retrieval for form auto-fill.
    """

    def embed(self, text_input: str) -> list[float]:
        """Return a 384-dimensional embedding vector for the given text."""
        model = _get_model()
        return model.encode(text_input, convert_to_numpy=True).tolist()

    def find_similar_answer(
        self,
        user_id: str,
        question: str,
        threshold: float = 0.75,
    ) -> str | None:
        """
        Search form_answers for the most semantically similar past question.

        Args:
            user_id: Restrict search to this user's answers.
            question: The form field label / question text.
            threshold: Minimum cosine similarity (0-1). Default 0.75.

        Returns:
            The best matching answer string, or None if nothing is similar enough.
        """
        try:
            embedding = self.embed(question)
            # pgvector <=> is cosine distance (lower = more similar)
            # similarity = 1 - distance
            row = db.session.execute(
                text("""
                    SELECT answer,
                           1 - (embedding <=> CAST(:emb AS vector)) AS similarity
                    FROM form_answers
                    WHERE user_id = CAST(:uid AS uuid)
                      AND embedding IS NOT NULL
                    ORDER BY embedding <=> CAST(:emb AS vector)
                    LIMIT 1
                """),
                {"emb": str(embedding), "uid": user_id},
            ).fetchone()

            if row and row.similarity >= threshold:
                log.info(
                    "rag_answer_found",
                    question=question[:60],
                    similarity=round(row.similarity, 3),
                )
                return row.answer

        except Exception as exc:
            log.warning("rag_search_failed", error=str(exc))

        return None

    def save_answer(
        self,
        user_id: str,
        question: str,
        answer: str,
        application_id: str | None = None,
        source: str = "AUTO",
    ) -> None:
        """
        Persist a Q&A pair with its embedding for future RAG lookups.

        Args:
            user_id: Owner of the answer.
            question: The form field label / question text.
            answer: The value that was filled.
            application_id: Optional — which application this came from.
            source: "AUTO" (agent-filled) or "MANUAL" (user-provided).
        """
        try:
            embedding = self.embed(question)
            fa = FormAnswer(
                user_id=uuid.UUID(user_id),
                application_id=uuid.UUID(application_id) if application_id else None,
                question=question,
                answer=answer,
                source=source,
                embedding=embedding,
            )
            db.session.add(fa)
            db.session.commit()
            log.info("answer_saved", source=source, question=question[:60])
        except Exception as exc:
            db.session.rollback()
            log.warning("save_answer_failed", error=str(exc))
