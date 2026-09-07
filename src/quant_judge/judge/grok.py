from __future__ import annotations

import json
import os
from typing import Any

import httpx
from pydantic import ValidationError

from quant_judge.judge.schemas import JudgeRequest, JudgeVerdict

GROK_SYSTEM_PROMPT = """You are a risk-aware Polymarket trading judge.
Return only valid JSON matching this schema:
{
  "action": "buy_yes" | "buy_no" | "hold" | "skip",
  "confidence": number between 0 and 1,
  "edge_estimate": number or null,
  "max_position_usd": number or null,
  "risk_flags": string[],
  "rationale": string,
  "model": string,
  "metadata": object
}

Only recommend buy_yes or buy_no when the signal has a clear edge and the market
resolution risk is acceptable. Use hold or skip when evidence is weak, ambiguous,
or outside risk limits.
"""


class GrokJudge:
    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = "grok-4.6",
        base_url: str = "https://api.x.ai/v1",
        timeout: float = 120.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("XAI_API_KEY")
        if not self.api_key:
            raise ValueError("XAI_API_KEY is required to use GrokJudge")

        self.model = model
        self.name = f"xai:{model}"
        self.base_url = base_url.rstrip("/")
        self._client = http_client or httpx.Client(timeout=timeout)
        self._owns_client = http_client is None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def judge(self, request: JudgeRequest) -> JudgeVerdict:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": GROK_SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(request)},
            ],
            "temperature": 0,
            "stream": False,
        }
        response = self._client.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        response.raise_for_status()

        content = _extract_chat_content(response.json())
        verdict = _parse_verdict(content)
        verdict.model = self.name
        return verdict


def _build_user_prompt(request: JudgeRequest) -> str:
    return (
        "Evaluate this Polymarket strategy signal. "
        "Return a conservative trading verdict as JSON.\n\n"
        f"{request.model_dump_json(indent=2)}"
    )


def _extract_chat_content(payload: dict[str, Any]) -> str:
    try:
        return payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("Unexpected xAI chat completion response shape") from exc


def _parse_verdict(content: str) -> JudgeVerdict:
    try:
        return JudgeVerdict.model_validate_json(content)
    except ValidationError:
        pass

    # Some models wrap JSON in prose or fences; keep the adapter tolerant for research runs.
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("Grok response did not contain a JSON object")

    return JudgeVerdict.model_validate(json.loads(content[start : end + 1]))
