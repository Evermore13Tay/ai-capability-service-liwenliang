import httpx

from config import Settings
from errors import CapabilityError


class SiliconFlowClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        if not settings.siliconflow_api_key:
            raise CapabilityError(
                code="MISSING_API_KEY",
                message="SiliconFlow API key is not configured.",
                status_code=500,
            )

    async def summarize_text(self, *, text: str, max_length: int) -> str:
        prompt = (
            f"Summarize the following text in no more than {max_length} characters. "
            "Return plain text only, with no bullets, quotes, or commentary.\n\n"
            f"{text}"
        )
        payload = {
            "model": self._settings.siliconflow_model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a concise summarization assistant.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": min(256, max(96, max_length * 2)),
            "enable_thinking": False,
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {self._settings.siliconflow_api_key}",
            "Content-Type": "application/json",
        }
        timeout = httpx.Timeout(self._settings.request_timeout_seconds)

        try:
            async with httpx.AsyncClient(
                base_url=self._settings.siliconflow_base_url,
                timeout=timeout,
            ) as client:
                response = await client.post("/chat/completions", json=payload, headers=headers)
                response.raise_for_status()
                body = response.json()
        except httpx.HTTPStatusError as exc:
            raise CapabilityError(
                code="UPSTREAM_HTTP_ERROR",
                message="SiliconFlow returned an error response.",
                details={"status_code": exc.response.status_code, "body": exc.response.text},
                status_code=502,
            ) from exc
        except httpx.HTTPError as exc:
            raise CapabilityError(
                code="UPSTREAM_NETWORK_ERROR",
                message="Failed to reach SiliconFlow.",
                details={"reason": str(exc)},
                status_code=502,
            ) from exc

        try:
            content = body["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise CapabilityError(
                code="UPSTREAM_RESPONSE_ERROR",
                message="SiliconFlow returned an unexpected payload.",
                details={"body": body},
                status_code=502,
            ) from exc

        if len(content) <= max_length:
            return content

        trimmed = content[: max_length - 3].rstrip() if max_length > 3 else content[:max_length]
        return f"{trimmed}..." if max_length > 3 else trimmed
