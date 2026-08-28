from __future__ import annotations

import json
from typing import Any, Protocol

import httpx

from polymarket_judge.judge.prompts import SYSTEM_PROMPT, build_judge_prompt
from polymarket_judge.schemas import (
    JudgeVerdict,
    MarketFeatures,
    RiskFlag,
    SignalAction,
    StrategySignal,
)


class LLMJudgeClient(Protocol):
    provider: str
    model: str

    def judge(self, signal: StrategySignal, features: MarketFeatures) -> JudgeVerdict:
        """Return a structured verdict for one signal."""


class OpenAICompatibleJudgeClient:
    """JSON judge client for OpenAI-compatible chat completion APIs."""

    def __init__(
        self,
        *,
        provider: str,
        model: str,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: float = 45.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout_seconds)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def judge(self, signal: StrategySignal, features: MarketFeatures) -> JudgeVerdict:
        response = self._client.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_judge_prompt(signal, features)},
                ],
                "response_format": {"type": "json_object"},
            },
        )
        response.raise_for_status()
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        parsed = _parse_json_object(content)
        return JudgeVerdict(
            judge_name=f"{self.provider}:{self.model}",
            provider=self.provider,
            model=self.model,
            action=SignalAction(parsed["action"]),
            confidence=float(parsed["confidence"]),
            edge=float(parsed.get("edge", signal.expected_edge)),
            risk_flags=[RiskFlag(flag) for flag in parsed.get("risk_flags", [])],
            rationale=str(parsed["rationale"]),
            raw_response=payload,
        )


class HeuristicJudgeClient:
    """Deterministic judge used for local development, CI, and API fallbacks."""

    provider = "local"

    def __init__(
        self,
        *,
        model: str = "heuristic-v1",
        min_edge: float = 0.03,
        min_liquidity_usd: float = 5_000,
        max_spread: float = 0.08,
    ) -> None:
        self.model = model
        self.min_edge = min_edge
        self.min_liquidity_usd = min_liquidity_usd
        self.max_spread = max_spread

    def judge(self, signal: StrategySignal, features: MarketFeatures) -> JudgeVerdict:
        risk_flags: list[RiskFlag] = []
        if features.liquidity_usd < self.min_liquidity_usd:
            risk_flags.append(RiskFlag.LOW_LIQUIDITY)
        if features.spread is None:
            risk_flags.append(RiskFlag.DATA_GAP)
        elif features.spread > self.max_spread:
            risk_flags.append(RiskFlag.WIDE_SPREAD)
        if abs(signal.expected_edge) < self.min_edge:
            risk_flags.append(RiskFlag.HIGH_UNCERTAINTY)

        action = signal.action
        confidence = min(signal.confidence, 0.65)
        if risk_flags or action == SignalAction.SKIP:
            action = SignalAction.HOLD if signal.action != SignalAction.SKIP else SignalAction.SKIP
            confidence = min(confidence, 0.45)

        return JudgeVerdict(
            judge_name="heuristic",
            provider=self.provider,
            model=self.model,
            action=action,
            confidence=confidence,
            edge=signal.expected_edge,
            risk_flags=risk_flags,
            rationale=_build_rationale(signal, risk_flags),
        )


def _build_rationale(signal: StrategySignal, risk_flags: list[RiskFlag]) -> str:
    if risk_flags:
        flags = ", ".join(flag.value for flag in risk_flags)
        return f"Downgraded signal because risk flags were present: {flags}."
    return (
        f"Accepted {signal.strategy_name} signal with edge "
        f"{signal.expected_edge:.3f} and confidence {signal.confidence:.2f}."
    )


def _parse_json_object(content: str | dict[str, Any]) -> dict[str, Any]:
    if isinstance(content, dict):
        return content
    parsed = json.loads(content)
    if not isinstance(parsed, dict):
        raise ValueError("LLM judge response must be a JSON object")
    return parsed
