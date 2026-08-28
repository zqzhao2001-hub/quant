from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from polymarket_judge.judge.llm_clients import (
    HeuristicJudgeClient,
    LLMJudgeClient,
    OpenAICompatibleJudgeClient,
)
from polymarket_judge.judge.orchestrator import JudgeOrchestrator, JudgeRoutingConfig


@dataclass(frozen=True)
class ProviderDefaults:
    base_url: str
    api_key_env: str


PROVIDER_DEFAULTS: dict[str, ProviderDefaults] = {
    "openai": ProviderDefaults(
        base_url="https://api.openai.com/v1",
        api_key_env="OPENAI_API_KEY",
    ),
    "xai": ProviderDefaults(
        base_url="https://api.x.ai/v1",
        api_key_env="XAI_API_KEY",
    ),
}


def build_orchestrator_from_config(
    config_path: str | Path = "config/judge.yaml",
    *,
    allow_heuristic_fallback: bool = True,
) -> JudgeOrchestrator:
    config = load_yaml_config(config_path)
    models = config.get("models", {})
    routing = config.get("routing", {})
    ensemble = config.get("ensemble", {})

    routing_config = JudgeRoutingConfig(
        min_liquidity_usd=float(routing.get("min_liquidity_usd", 5_000)),
        min_edge=float(routing.get("min_edge", 0.03)),
        strong_judge_edge_band=float(routing.get("strong_judge_edge_band", 0.04)),
        strong_judge_min_notional_usd=float(
            routing.get("strong_judge_min_notional_usd", 250)
        ),
        min_trade_confidence=float(ensemble.get("min_trade_confidence", 0.70)),
        max_risk_flags_for_trade=int(ensemble.get("max_risk_flags_for_trade", 1)),
        require_unanimous_for_live=bool(routing.get("require_unanimous_for_live", True)),
    )

    return JudgeOrchestrator(
        cheap_judge=build_judge_client(
            "cheap",
            models.get("cheap", {}),
            allow_heuristic_fallback=allow_heuristic_fallback,
        ),
        strong_judge=build_judge_client(
            "strong",
            models.get("strong", {}),
            allow_heuristic_fallback=allow_heuristic_fallback,
        ),
        config=routing_config,
    )


def build_judge_client(
    role: str,
    model_config: dict[str, Any],
    *,
    allow_heuristic_fallback: bool = True,
) -> LLMJudgeClient:
    provider = str(model_config.get("provider", "local")).lower()
    model = str(model_config.get("model", f"{role}-heuristic"))

    if provider in {"local", "heuristic"}:
        return HeuristicJudgeClient(model=model)

    defaults = PROVIDER_DEFAULTS.get(provider)
    if defaults is None:
        if allow_heuristic_fallback:
            return HeuristicJudgeClient(model=f"{role}-{provider}-fallback")
        raise ValueError(f"Unsupported judge provider: {provider}")

    api_key_env = str(model_config.get("api_key_env") or defaults.api_key_env)
    api_key = os.getenv(api_key_env)
    if not api_key:
        if allow_heuristic_fallback:
            return HeuristicJudgeClient(model=f"{role}-{provider}-missing-key")
        raise RuntimeError(f"Missing API key environment variable: {api_key_env}")

    return OpenAICompatibleJudgeClient(
        provider=provider,
        model=model,
        api_key=api_key,
        base_url=str(model_config.get("base_url") or defaults.base_url),
        timeout_seconds=float(model_config.get("timeout_seconds", 45.0)),
    )


def load_yaml_config(config_path: str | Path) -> dict[str, Any]:
    with Path(config_path).open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}
    if not isinstance(payload, dict):
        raise ValueError("Judge config must be a YAML object")
    return payload
