from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Protocol

from quant_judge.judge.schemas import (
    JudgeAction,
    JudgeRequest,
    JudgeVerdict,
    RiskFlag,
    SignalSide,
)


class JudgeModel(Protocol):
    name: str

    def judge(self, request: JudgeRequest) -> JudgeVerdict:
        """Return a structured verdict for a strategy signal."""


@dataclass(frozen=True)
class PrefilterConfig:
    min_absolute_edge: float = 0.03
    min_market_price: float = 0.03
    max_market_price: float = 0.97
    max_spread: float = 0.08
    min_liquidity_usd: float = 500.0


class RuleBasedPrefilter:
    def __init__(self, config: PrefilterConfig | None = None) -> None:
        self.config = config or PrefilterConfig()

    def judge(self, request: JudgeRequest) -> JudgeVerdict | None:
        signal = request.signal
        flags = list(signal.risk_flags)

        if abs(signal.signed_edge) < self.config.min_absolute_edge:
            flags.append(RiskFlag.EDGE_TOO_SMALL)

        if not self.config.min_market_price <= signal.market_price <= self.config.max_market_price:
            flags.append(RiskFlag.PRICE_OUT_OF_RANGE)

        if signal.spread is not None and signal.spread > self.config.max_spread:
            flags.append(RiskFlag.WIDE_SPREAD)

        if (
            signal.liquidity_usd is not None
            and signal.liquidity_usd < self.config.min_liquidity_usd
        ):
            flags.append(RiskFlag.LOW_LIQUIDITY)

        if not flags:
            return None

        return JudgeVerdict(
            action=JudgeAction.SKIP,
            confidence=1.0,
            edge_estimate=signal.signed_edge,
            risk_flags=flags,
            rationale="Rule prefilter rejected the signal before LLM escalation.",
            model="rule_prefilter",
        )


class EnsembleJudge:
    def __init__(
        self,
        models: list[JudgeModel],
        prefilter: RuleBasedPrefilter | None = None,
        disagreement_action: JudgeAction = JudgeAction.HOLD,
    ) -> None:
        self.models = models
        self.prefilter = prefilter or RuleBasedPrefilter()
        self.disagreement_action = disagreement_action

    def judge(self, request: JudgeRequest) -> JudgeVerdict:
        prefilter_verdict = self.prefilter.judge(request)
        if prefilter_verdict is not None:
            return prefilter_verdict

        verdicts = [model.judge(request) for model in self.models]
        if not verdicts:
            return _fallback_rules_verdict(request)

        action_counts = Counter(verdict.action for verdict in verdicts)
        top_action, top_count = action_counts.most_common(1)[0]
        has_majority = top_count > len(verdicts) / 2

        risk_flags = [flag for verdict in verdicts for flag in verdict.risk_flags]
        if not has_majority:
            risk_flags.append(RiskFlag.MODEL_DISAGREEMENT)

        action = top_action if has_majority else self.disagreement_action
        confidence = sum(verdict.confidence for verdict in verdicts) / len(verdicts)

        max_position_usd = None
        if action in {JudgeAction.BUY_YES, JudgeAction.BUY_NO}:
            trade_sizes = [
                verdict.max_position_usd
                for verdict in verdicts
                if verdict.action == action and verdict.max_position_usd is not None
            ]
            max_position_usd = min(trade_sizes) if trade_sizes else 1.0

        return JudgeVerdict(
            action=action,
            confidence=confidence,
            edge_estimate=request.signal.signed_edge,
            max_position_usd=max_position_usd,
            risk_flags=risk_flags,
            rationale="; ".join(verdict.rationale for verdict in verdicts),
            model="ensemble",
            metadata={"member_models": [verdict.model for verdict in verdicts]},
        )


def _fallback_rules_verdict(request: JudgeRequest) -> JudgeVerdict:
    signal = request.signal
    action = JudgeAction.BUY_YES if signal.side == SignalSide.YES else JudgeAction.BUY_NO

    return JudgeVerdict(
        action=action,
        confidence=min(0.75, max(0.0, abs(signal.signed_edge) * 10)),
        edge_estimate=signal.signed_edge,
        max_position_usd=1.0,
        rationale="No model judges configured; using edge-only fallback for research mode.",
        model="fallback_rules",
    )
