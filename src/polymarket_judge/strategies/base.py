from __future__ import annotations

from abc import ABC, abstractmethod

from polymarket_judge.schemas import MarketFeatures, StrategySignal


class Strategy(ABC):
    name: str

    @abstractmethod
    def generate_signal(self, features: MarketFeatures) -> StrategySignal:
        """Generate one signal for a market snapshot."""
