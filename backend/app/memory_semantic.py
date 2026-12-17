"""Semantic memory retrieval using local embeddings.

Finds relevant past journal entries by computing cosine similarity
between the current entry and historical entries using local embeddings.
"""
import logging
import math
from typing import Optional
import ollama
from app.config import get_settings
from app.models import Message

logger = logging.getLogger(__name__)

# Embedding model (should be available in Ollama)
EMBEDDING_MODEL = "nomic-embed-text"

# Default similarity threshold for considering an entry "relevant"
DEFAULT_SIMILARITY_THRESHOLD = 0.72

# Maximum number of relevant entries to return
DEFAULT_MAX_RELEVANT = 3


class SemanticMemory:
    """Retrieves semantically relevant past journal entries."""

    def __init__(self, ollama_host: Optional[str] = None, embedding_model: str = EMBEDDING_MODEL):
        self.settings = get_settings()
        self.ollama_host = ollama_host or self.settings.ollama_host
        self.client = ollama.AsyncClient(host=self.ollama_host)
        self.embedding_model = embedding_model
        self._embedding_cache: dict[int, list[float]] = {}  # message_id -> embedding
        self._indexed_message_ids: set[int] = set()
        self._model_verified = False

    async def _verify_model(self) -> bool:
        """Verify embedding model is available in Ollama."""
        if self._model_verified:
            return True
        try:
            models = await self.client.list()
            model_names = [m["name"] for m in models.get("models", [])]
            if self.embedding_model not in model_names:
                logger.warning(
                    "Embedding model '%s' not found in Ollama. "
                    "Semantic memory will be unavailable. "
                    "Run: `ollama pull %s`",
                    self.embedding_model, self.embedding_model
                )
                self._model_verified = True  # Don't retry
                return False
            self._model_verified = True
            return True
        except Exception as e:
            logger.warning("Could not verify embedding model: %s", e)
            self._model_verified = True
            return False

    async def embed_text(self, text: str) -> Optional[list[float]]:
        """Generate embedding for a text string."""
        if not await self._verify_model():
            return None
        try:
            response = await self.client.embeddings(
                model=self.embedding_model,
                prompt=text,
            )
            embedding = response.get("embedding")
            if embedding:
                return embedding
            return None
        except Exception as e:
            logger.error("Failed to generate embedding: %s", e)
            return None

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _update_cache(self, message_id: int, embedding: list[float]) -> None:
        """Add or update an embedding in the cache."""
        self._embedding_cache[message_id] = embedding
        self._indexed_message_ids.add(message_id)

    def _remove_from_cache(self, message_id: int) -> None:
        """Remove an embedding from the cache."""
        self._embedding_cache.pop(message_id, None)
        self._indexed_message_ids.discard(message_id)

    async def index_message(self, message: Message) -> bool:
        """Generate and cache embedding for a single user message."""
        if message.role != "user":
            return False
        embedding = await self.embed_text(message.content)
        if embedding:
            self._update_cache(message.id, embedding)
            return True
        return False

    async def index_messages(self, messages: list[Message]) -> int:
        """Build embeddings for all user messages (rebuilds full index)."""
        if not await self._verify_model():
            return 0

        user_messages = [m for m in messages if m.role == "user"]
        if not user_messages:
            return 0

        # Clear and rebuild
        self._embedding_cache.clear()
        self._indexed_message_ids.clear()

        indexed = 0
        for msg in user_messages:
            embedding = await self.embed_text(msg.content)
            if embedding:
                self._update_cache(msg.id, embedding)
                indexed += 1

        logger.info("Semantic memory indexed %d user messages", indexed)
        return indexed

    async def find_relevant(
        self,
        query: str,
        k: int = DEFAULT_MAX_RELEVANT,
        threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
        exclude_id: Optional[int] = None,
    ) -> list[tuple[int, float]]:
        """
        Find relevant past entries for a query.

        Returns:
            List of (message_id, similarity_score) tuples, sorted by relevance.
        """
        if not self._embedding_cache:
            return []

        query_embedding = await self.embed_text(query)
        if not query_embedding:
            return []

        # Score all cached embeddings
        scored = []
        for msg_id, emb in self._embedding_cache.items():
            if exclude_id and msg_id == exclude_id:
                continue
            similarity = self._cosine_similarity(query_embedding, emb)
            if similarity >= threshold:
                scored.append((msg_id, similarity))

        # Sort by similarity descending
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]

    def is_available(self) -> bool:
        """Check if semantic memory is available (model verified and cache populated)."""
        return self._model_verified and bool(self._embedding_cache)


# Global instance (initialized on first use)
_semantic_memory: Optional[SemanticMemory] = None


def get_semantic_memory() -> SemanticMemory:
    """Get or create the shared semantic memory singleton."""
    global _semantic_memory
    if _semantic_memory is None:
        _semantic_memory = SemanticMemory()
    return _semantic_memory