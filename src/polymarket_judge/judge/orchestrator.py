from __future__ import annotations

from dataclasses import dataclass

from polymarket_judge.judge.llm_clients import HeuristicJudgeClient, LLMJudgeClient
from polymarket_judge.schemas import (
    EnsembleVerdict,
    JudgeVerdict,
    MarketFeatures,
    RiskFlag,
    SignalAction,
    StrategySignal,
)


@dataclass(frozen=True)
class JudgeRoutingConfig:
    min_liquidity_usd: float = 5_000
    min_edge: float = 0.03
    strong_judge_edge_band: float = 0.04
    strong_judge_min_notional_usd: float = 250
    min_trade_confidence: float = 0.70
    max_risk_flags_for_trade: int = 1
    require_unanimous_for_live: bool = True


class JudgeOrchestrator:
    def __init__(
        self,
        *,
        cheap_judge: LLMJudgeClient | None = None,
        strong_judge: LLMJudgeClient | None = None,
        config: JudgeRoutingConfig | None = None,
    ) -> None:
        self.config = config or JudgeRoutingConfig()
        self.cheap_judge = cheap_judge or HeuristicJudgeClient(
            model="cheap-heuristic",
            min_edge=self.config.min_edge,
            min_liquidity_usd=self.config.min_liquidity_usd,
        )
        self.strong_judge = strong_judge or HeuristicJudgeClient(
            model="strong-heuristic",
            min_edge=self.config.min_edge,
            min_liquidity_usd=self.config.min_liquidity_usd,
        )

    def evaluate(self, signal: StrategySignal, features: MarketFeatures) -> EnsembleVerdict:
        rule_verdict = self._rule_prefilter(signal, features)
        if (
            rule_verdict.action in {SignalAction.SKIP, SignalAction.HOLD}
            and rule_verdict.risk_flags
        ):
            return self._ensemble(signal, [rule_verdict], used_strong_judge=False)

        verdicts = [rule_verdict, self.cheap_judge.judge(signal, features)]
        used_strong = False
        if self._should_escalate(signal, verdicts):
            verdicts.append(self.strong_judge.judge(signal, features))
            used_strong = True

        return self._ensemble(signal, verdicts, used_strong_judge=used_strong)

    def _rule_prefilter(
        self,
        signal: StrategySignal,
        features: MarketFeatures,
    ) -> JudgeVerdict:
        risk_flags: list[RiskFlag] = []
        action = signal.action
        confidence = signal.confidence

        if features.liquidity_usd < self.config.min_liquidity_usd:
            risk_flags.append(RiskFlag.LOW_LIQUIDITY)
        if features.spread is None:
            risk_flags.append(RiskFlag.DATA_GAP)
        if abs(signal.expected_edge) < self.config.min_edge:
            risk_flags.append(RiskFlag.HIGH_UNCERTAINTY)
        if signal.action in {SignalAction.BUY, SignalAction.SELL} and signal.notional_usd <= 0:
            risk_flags.append(RiskFlag.DATA_GAP)

        if risk_flags:
            action = SignalAction.HOLD if signal.action != SignalAction.SKIP else SignalAction.SKIP
            confidence = min(confidence, 0.40)

        rationale = "Rule prefilter passed." if not risk_flags else "Rule prefilter blocked trade."
        return JudgeVerdict(
            judge_name="rule_prefilter",
            provider="local",
            model="rules-v1",
            action=action,
            confidence=confidence,
            edge=signal.expected_edge,
            risk_flags=risk_flags,
            rationale=rationale,
        )

    def _should_escalate(self, signal: StrategySignal, verdicts: list[JudgeVerdict]) -> bool:
        actions = {verdict.action for verdict in verdicts}
        if len(actions) > 1:
            return True
        if signal.notional_usd >= self.config.strong_judge_min_notional_usd:
            return True
        return abs(signal.expected_edge) <= self.config.strong_judge_edge_band

    def _ensemble(
        self,
        signal: StrategySignal,
        verdicts: list[JudgeVerdict],
        *,
        used_strong_judge: bool,
    ) -> EnsembleVerdict:
        risk_flags = sorted(
            {flag for verdict in verdicts for flag in verdict.risk_flags},
            key=lambda flag: flag.value,
        )
        average_confidence = sum(verdict.confidence for verdict in verdicts) / len(verdicts)
        average_edge = sum(verdict.edge for verdict in verdicts) / len(verdicts)
        actions = [verdict.action for verdict in verdicts]
        final_action = _majority_action(actions)

        if self.config.require_unanimous_for_live and len(set(actions)) > 1:
            final_action = SignalAction.HOLD
            risk_flags.append(RiskFlag.PROMPT_DISAGREEMENT)

        if average_confidence < self.config.min_trade_confidence:
            final_action = SignalAction.HOLD
        if len(risk_flags) > self.config.max_risk_flags_for_trade:
            final_action = SignalAction.HOLD

        rationale = " | ".join(f"{verdict.judge_name}: {verdict.rationale}" for verdict in verdicts)
        return EnsembleVerdict(
            signal=signal,
            verdicts=verdicts,
            final_action=final_action,
            confidence=average_confidence,
            edge=average_edge,
            risk_flags=risk_flags,
            rationale=rationale,
            used_strong_judge=used_strong_judge,
        )


def _majority_action(actions: list[SignalAction]) -> SignalAction:
    counts = {action: actions.count(action) for action in set(actions)}
    return max(counts, key=counts.get)
