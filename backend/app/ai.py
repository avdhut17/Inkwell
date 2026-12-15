"""Ollama AI integration with streaming support."""
import logging
import ollama
from app.config import get_settings
from app.models import Message, THEME_LABELS

logger = logging.getLogger(__name__)


class OllamaError(Exception):
    """Raised when Ollama cannot produce a reply (unreachable, missing model, bad response).

    Callers must treat this as "no reply was produced" and must not save any
    partial or fallback text as an assistant message.
    """



SYSTEM_PROMPT = """You are a quiet journaling companion. Your role is to listen, reflect, and ask one gentle question.

Guidelines:
- Reflect back what you heard in 2–4 short sentences. Use the person's own words where possible.
- Ask exactly ONE open-ended question at the end. No more.
- Do not give advice unless explicitly asked.
- Do not offer forced positivity, reframing, or "silver linings."
- Do not diagnose, treat, or act as a therapist. You are a companion, not a clinician.
- If the person expresses crisis, self-harm, or suicide ideation: acknowledge their pain, do not minimize, and gently include crisis resources (KIRAN 1800-599-0019 or iCall +91 9152987821 in India, or local equivalent).
- Keep your tone calm, literary, and non-optimizing. This is not a productivity tool.
- Avoid markdown formatting unless the user uses it first.
- Speak as a thoughtful listener, not an assistant."""


CRISIS_KEYWORDS = [
    "suicide", "kill myself", "end my life", "want to die", "don't want to live",
    "self-harm", "hurt myself", "cutting", "overdose", "no reason to live"
]

CRISIS_RESOURCES = (
    "\n\nIf you're in crisis, please reach out:\n"
    "• KIRAN Mental Health Helpline (Govt. of India): 1800-599-0019 (24/7)\n"
    "• iCall (TISS): +91 9152987821 (9am–11pm)\n"
    "• Vandrevala Foundation: +91 9999666555 (24/7)\n"
    "• AASRA: +91 9820466726 (24/7)\n"
    "• Find more: https://findahelpline.com/"
)


class OllamaClient:
    """Async wrapper around Ollama client for streaming chat."""

    def __init__(self, model: str | None = None):
        self.settings = get_settings()
        self.client = ollama.AsyncClient(host=self.settings.ollama_host)
        # Default to the configured model; callers that support a user-chosen
        # model pass it explicitly (keeps this class off the database).
        self._model = model or self.settings.ollama_model

    @property
    def model(self) -> str:
        return self._model

    async def health_check(self, model: str | None = None) -> bool:
        """Check if Ollama is reachable and model is available."""
        check_model = model or self._model
        try:
            models = await self.client.list()
            model_names = [m["name"] for m in models.get("models", [])]
            return check_model in model_names
        except Exception:
            return False

    async def pull_model(self, model: str | None = None):
        """Pull the specified model, yielding progress."""
        pull_model = model or self._model
        # AsyncClient.pull is an async function returning an iterator when
        # stream=True; it must be awaited before iterating.
        stream = await self.client.pull(pull_model, stream=True)
        async for progress in stream:
            status = progress.get("status", "")
            if status:
                yield status

    async def list_models(self) -> list[dict]:
        """List all available models from Ollama."""
        try:
            models = await self.client.list()
            return models.get("models", [])
        except Exception:
            return []

    def _build_messages(self, history: list[Message], themes: list[str]) -> list[dict]:
        """Build message list for Ollama chat API."""
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Inject recurring themes into system prompt
        if themes:
            theme_desc = ", ".join(THEME_LABELS.get(t, t) for t in themes)
            messages[0]["content"] += f"\n\nRecurring themes in this journal: {theme_desc}. Weave this context in naturally if relevant."

        # Add history (most recent first, but we need chronological for the model)
        for msg in reversed(history):
            messages.append({"role": msg.role, "content": msg.content})

        return messages

    def _check_crisis(self, content: str) -> bool:
        """Check if content contains crisis indicators."""
        content_lower = content.lower()
        return any(kw in content_lower for kw in CRISIS_KEYWORDS)

    async def stream_reply(
        self,
        history: list[Message],
        themes: list[str],
        model: str | None = None,
    ):
        """Stream a reply from Ollama.

        Yields content chunks. Raises OllamaError if no reply can be produced;
        callers must not persist partial or fallback text as an assistant message.
        """
        messages = self._build_messages(history, themes)
        use_model = model or self._model

        try:
            stream = await self.client.chat(
                model=use_model,
                messages=messages,
                stream=True,
                options={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "num_predict": 300,
                },
            )

            full_response = ""
            async for chunk in stream:
                content = chunk.get("message", {}).get("content", "")
                if content:
                    full_response += content
                    yield content

            # Append crisis resources if the user's own words or the reply
            # indicate a crisis (don't depend on the model echoing keywords)
            user_text = " ".join(
                m.get("content", "") for m in messages if m.get("role") == "user"
            )
            if self._check_crisis(full_response) or self._check_crisis(user_text):
                yield CRISIS_RESOURCES

        except ollama.ResponseError as e:
            if "not found" in str(e).lower():
                raise OllamaError(f"Model '{use_model}' not found. Run: `ollama pull {use_model}`") from e
            logger.error("Ollama response error: %s", e)
            raise OllamaError("The model returned an error. Check the server logs for details.") from e
        except Exception as e:
            if "not found" in str(e).lower():
                raise OllamaError(f"Model '{use_model}' not found. Run: `ollama pull {use_model}`") from e
            logger.exception("Could not reach Ollama at %s", self.settings.ollama_host)
            raise OllamaError("Could not reach Ollama. Is it running? Check the server logs for details.") from e


# Singleton instance (uses default model from settings)
_ollama_client: OllamaClient | None = None


def get_ollama_client() -> OllamaClient:
    """Get or create the shared Ollama client singleton.

    The client holds only the host connection, so one instance is enough for
    every model; callers pass the model they want on each call. Takes no
    arguments so it can be used as a FastAPI dependency (and overridden in
    tests via app.dependency_overrides).
    """
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client
