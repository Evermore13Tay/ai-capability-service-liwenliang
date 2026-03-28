import re

from pydantic import ValidationError

from config import Settings
from errors import CapabilityError
from schemas import TextSummaryInput
from siliconflow_client import SiliconFlowClient


class CapabilityService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def run(self, capability: str, payload: dict) -> str:
        if capability == "text_summary":
            return await self._run_text_summary(payload)

        raise CapabilityError(
            code="UNSUPPORTED_CAPABILITY",
            message=f"Capability '{capability}' is not supported.",
            status_code=400,
        )

    async def _run_text_summary(self, payload: dict) -> str:
        try:
            summary_input = TextSummaryInput.model_validate(payload)
        except ValidationError as exc:
            raise CapabilityError(
                code="INVALID_INPUT",
                message="Invalid input for capability 'text_summary'.",
                details=exc.errors(),
                status_code=422,
            ) from exc

        provider = self._resolve_provider()
        if provider == "siliconflow":
            client = SiliconFlowClient(self._settings)
            return await client.summarize_text(
                text=summary_input.text,
                max_length=summary_input.max_length,
            )

        return self._mock_summary(
            text=summary_input.text,
            max_length=summary_input.max_length,
        )

    def _resolve_provider(self) -> str:
        provider = self._settings.capability_provider.strip().lower()
        if provider == "auto":
            return "siliconflow" if self._settings.siliconflow_api_key else "mock"
        if provider in {"siliconflow", "mock"}:
            return provider

        raise CapabilityError(
            code="INVALID_CONFIGURATION",
            message="CAPABILITY_PROVIDER must be one of: auto, siliconflow, mock.",
            status_code=500,
        )

    def _mock_summary(self, *, text: str, max_length: int) -> str:
        normalized = re.sub(r"\s+", " ", text).strip()
        if len(normalized) <= max_length:
            return normalized

        sentences = re.split(r"(?<=[.!?\u3002\uFF01\uFF1F])\s+", normalized)
        parts: list[str] = []

        for sentence in sentences:
            candidate = " ".join(parts + [sentence]).strip()
            if candidate and len(candidate) <= max_length:
                parts.append(sentence)
                continue
            break

        if parts:
            summary = " ".join(parts).strip()
        else:
            summary = normalized[:max_length].rstrip()

        if len(summary) >= len(normalized):
            return summary

        suffix = "..." if max_length > 3 else ""
        trimmed = summary[: max_length - len(suffix)].rstrip() if suffix else summary[:max_length]
        return f"{trimmed}{suffix}"
