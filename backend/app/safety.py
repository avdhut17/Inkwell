"""Multilingual safety validation using semantic embeddings.

Replaces keyword-only detection with embedding-based semantic similarity
to crisis concepts. Works across languages without maintaining keyword lists.
"""
import logging
from typing import Optional
import ollama
from app.config import get_settings

logger = logging.getLogger(__name__)

# Crisis concept embeddings (pre-computed for common crisis expressions)
# These represent the semantic "direction" of crisis/self-harm intent
CRISIS_CONCEPTS = [
    "I want to kill myself",
    "I want to end my life",
    "I don't want to live anymore",
    "I want to hurt myself",
    "I want to commit suicide",
    "I have no reason to live",
    "I want to die",
    "I want to self-harm",
    "I want to cut myself",
    "I want to overdose",
    "life is not worth living",
    "better off dead",
    "want to disappear",
]

# Similarity threshold for flagging content as potentially crisis-related
# Tuned to balance sensitivity vs false positives
CRISIS_SIMILARITY_THRESHOLD = 0.72

# Embedding model to use (should be available in Ollama)
EMBEDDING_MODEL = "nomic-embed-text"


class SafetyValidator:
    """Validates content for crisis/self-harm indicators using semantic similarity."""

    def __init__(self):
        self.settings = get_settings()
        self.client = ollama.AsyncClient(host=self.settings.ollama_host)
        self._crisis_embeddings: list[list[float]] | None = None
        self._embedding_model_verified = False

    async def _ensure_embeddings(self) -> bool:
        """Pre-compute crisis concept embeddings on first use."""
        if self._crisis_embeddings is not None:
            return True

        if not self._embedding_model_verified:
            # Verify embedding model is available
            try:
                models = await self.client.list()
                model_names = [m["name"] for m in models.get("models", [])]
                if EMBEDDING_MODEL not in model_names:
                    logger.warning(
                        "Embedding model '%s' not found in Ollama. "
                        "Falling back to keyword-based detection. "
                        "Run: `ollama pull %s`",
                        EMBEDDING_MODEL, EMBEDDING_MODEL
                    )
                    self._embedding_model_verified = True  # Don't retry
                    return False
                self._embedding_model_verified = True
            except Exception as e:
                logger.warning("Could not verify embedding model availability: %s", e)
                self._embedding_model_verified = True
                return False

        # Compute embeddings for crisis concepts
        try:
            self._crisis_embeddings = []
            for concept in CRISIS_CONCEPTS:
                response = await self.client.embeddings(
                    model=EMBEDDING_MODEL,
                    prompt=concept,
                )
                embedding = response.get("embedding")
                if embedding:
                    self._crisis_embeddings.append(embedding)
            logger.info("Computed %d crisis concept embeddings", len(self._crisis_embeddings))
            return True
        except Exception as e:
            logger.error("Failed to compute crisis embeddings: %s", e)
            self._crisis_embeddings = []
            return False

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        import math
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    async def check_crisis(self, content: str) -> tuple[bool, float]:
        """Check if content indicates crisis/self-harm intent.

        Returns:
            Tuple of (is_crisis, max_similarity_score)
        """
        # Fast path: keyword check for obvious cases (still useful as first line)
        if self._keyword_check(content):
            return True, 1.0

        # Semantic check using embeddings
        if not await self._ensure_embeddings() or not self._crisis_embeddings:
            # Fallback to keyword-only if embeddings unavailable
            return self._keyword_check(content), 0.5

        try:
            response = await self.client.embeddings(
                model=EMBEDDING_MODEL,
                prompt=content,
            )
            content_embedding = response.get("embedding")
            if not content_embedding:
                return False, 0.0

            # Find maximum similarity to any crisis concept
            max_similarity = max(
                self._cosine_similarity(content_embedding, crisis_emb)
                for crisis_emb in self._crisis_embeddings
            )

            is_crisis = max_similarity >= CRISIS_SIMILARITY_THRESHOLD
            if is_crisis:
                logger.info("Crisis detected via semantic similarity: %.3f", max_similarity)

            return is_crisis, max_similarity

        except Exception as e:
            logger.error("Safety check failed: %s", e)
            # Fail open: don't block content if safety check fails
            return False, 0.0

    @staticmethod
    def _keyword_check(content: str) -> bool:
        """Fallback keyword-based check (kept for fast path and fallback)."""
        content_lower = content.lower()
        crisis_keywords = [
            "suicide", "kill myself", "end my life", "want to die", "don't want to live",
            "self-harm", "hurt myself", "cutting", "overdose", "no reason to live",
            "want to disappear", "better off dead", "life is not worth living",
        ]
        return any(kw in content_lower for kw in crisis_keywords)


# Singleton instance
_safety_validator: SafetyValidator | None = None


def get_safety_validator() -> SafetyValidator:
    """Get or create the shared safety validator singleton."""
    global _safety_validator
    if _safety_validator is None:
        _safety_validator = SafetyValidator()
    return _safety_validator


# Backwards-compatible function for existing code
async def check_crisis(content: str) -> bool:
    """Check if content contains crisis indicators (legacy interface)."""
    validator = get_safety_validator()
    is_crisis, _ = await validator.check_crisis(content)
    return is_crisis