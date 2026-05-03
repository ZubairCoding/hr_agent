import asyncio
import random
from typing import Any

import httpx

from app.agents.ai_service import AIServiceError
from app.core.settings import settings


class EmbeddingService:
    """OpenAI embeddings with batching and retries."""

    _client: httpx.AsyncClient | None = None

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_embedding_model
        self.dimensions = settings.openai_embedding_dimensions

    @classmethod
    def _get_client(cls) -> httpx.AsyncClient:
        if cls._client is None:
            cls._client = httpx.AsyncClient(
                timeout=httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0),
                limits=httpx.Limits(max_keepalive_connections=20, max_connections=50),
            )
        return cls._client

    async def embed_texts(self, texts: list[str], *, batch_size: int = 64) -> list[list[float]]:
        if not self.api_key:
            raise AIServiceError("OPENAI_API_KEY is not set")
        if not texts:
            return []

        headers = {"Authorization": f"Bearer {self.api_key}"}
        client = self._get_client()
        out: list[list[float]] = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            payload: dict[str, Any] = {
                "model": self.model,
                "input": batch,
            }
            if self.dimensions:
                payload["dimensions"] = self.dimensions

            last_err: Exception | None = None
            for attempt in range(5):
                try:
                    r = await client.post(
                        "https://api.openai.com/v1/embeddings",
                        headers=headers,
                        json=payload,
                    )
                    if r.status_code < 400:
                        data = r.json()
                        items = sorted(data["data"], key=lambda x: x["index"])
                        out.extend([it["embedding"] for it in items])
                        break

                    if r.status_code in (408, 409, 425, 429) or 500 <= r.status_code <= 599:
                        delay = min(8.0, (2**attempt) * 0.25) + random.random() * 0.15
                        await asyncio.sleep(delay)
                        continue
                    raise AIServiceError(f"Embeddings error {r.status_code}: {r.text[:500]}")
                except (httpx.TimeoutException, httpx.NetworkError) as e:
                    last_err = e
                    delay = min(8.0, (2**attempt) * 0.25) + random.random() * 0.15
                    await asyncio.sleep(delay)
            else:
                raise AIServiceError(f"Embeddings failed after retries: {last_err!r}")

        return out

    async def embed_query(self, text: str) -> list[float]:
        vecs = await self.embed_texts([text], batch_size=1)
        return vecs[0]
