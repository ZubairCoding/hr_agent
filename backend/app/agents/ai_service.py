import asyncio
import json
import random
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.core.settings import settings


class AIServiceError(RuntimeError):
    pass


TModel = TypeVar("TModel", bound=BaseModel)


class AIService:
    """OpenAI Responses API over HTTPX — single integration point for all agents."""

    _client: httpx.AsyncClient | None = None

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model

    @classmethod
    def _get_client(cls) -> httpx.AsyncClient:
        if cls._client is None:
            timeout = httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0)
            limits = httpx.Limits(max_keepalive_connections=20, max_connections=50)
            cls._client = httpx.AsyncClient(timeout=timeout, limits=limits)
        return cls._client

    async def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise AIServiceError("OPENAI_API_KEY is not set")

        headers = {"Authorization": f"Bearer {self.api_key}"}
        client = self._get_client()

        last_err: Exception | None = None
        for attempt in range(5):
            try:
                r = await client.post(
                    "https://api.openai.com/v1/responses",
                    headers=headers,
                    json=payload,
                )
                if r.status_code < 400:
                    return r.json()

                # Retry transient errors
                if r.status_code in (408, 409, 425, 429) or 500 <= r.status_code <= 599:
                    delay = min(8.0, (2**attempt) * 0.25) + random.random() * 0.15
                    await asyncio.sleep(delay)
                    continue

                raise AIServiceError(f"OpenAI error {r.status_code}: {r.text[:500]}")
            except (httpx.TimeoutException, httpx.NetworkError) as e:
                last_err = e
                delay = min(8.0, (2**attempt) * 0.25) + random.random() * 0.15
                await asyncio.sleep(delay)
                continue

        raise AIServiceError(f"OpenAI request failed after retries: {last_err!r}")

    @staticmethod
    def _extract_text(resp: dict[str, Any]) -> str:
        out: list[str] = []
        for item in resp.get("output", []) or []:
            for c in item.get("content", []) or []:
                if c.get("type") == "output_text":
                    out.append(c.get("text", ""))
        return "\n".join([t for t in out if t]).strip()

    async def generate_text(self, *, system: str, user: str, temperature: float = 0.2) -> str:
        resp = await self._post(
            {
                "model": self.model,
                "temperature": temperature,
                "input": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            }
        )
        return self._extract_text(resp)

    async def generate_json(
        self,
        *,
        system: str,
        user: str,
        json_schema: dict[str, Any],
    ) -> dict[str, Any]:
        resp = await self._post(
            {
                "model": self.model,
                "temperature": 0.0,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "result", "schema": json_schema, "strict": True},
                },
                "input": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            }
        )
        text = self._extract_text(resp)
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise AIServiceError(f"Model did not return valid JSON: {text[:500]}") from e

    async def generate_text_stream(
        self, *, system: str, user: str, temperature: float = 0.2
    ):
        """Stream completion tokens via Chat Completions API (SSE)."""
        if not self.api_key:
            raise AIServiceError("OPENAI_API_KEY is not set")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": temperature,
            "stream": True,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        client = self._get_client()
        async with client.stream(
            "POST",
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=payload,
        ) as r:
            if r.status_code >= 400:
                body = await r.aread()
                raise AIServiceError(f"OpenAI stream error {r.status_code}: {body[:500]!r}")
            async for line in r.aiter_lines():
                if not line:
                    continue
                if not line.startswith("data: "):
                    continue
                data = line[6:]
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                choices = chunk.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                piece = delta.get("content")
                if piece:
                    yield piece

    async def generate_json_model(
        self,
        *,
        system: str,
        user: str,
        json_schema: dict[str, Any],
        response_model: type[TModel],
    ) -> TModel:
        data = await self.generate_json(system=system, user=user, json_schema=json_schema)
        try:
            return response_model.model_validate(data)
        except Exception as e:  # pydantic ValidationError without importing typing_extensions
            raise AIServiceError(f"Model JSON failed validation for {response_model.__name__}: {data}") from e
