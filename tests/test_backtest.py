from polymarket_judge.backtest import BacktestRunner, HistoricalSample
from polymarket_judge.judge.orchestrator import JudgeOrchestrator, JudgeRoutingConfig
from polymarket_judge.schemas import MarketFeatures, PolymarketMarket
from polymarket_judge.strategies import SimpleValueStrategy


def test_backtest_runner_generates_report() -> None:
    strategy = SimpleValueStrategy(min_edge=0.005, notional_usd=100)
    judge = JudgeOrchestrator(config=JudgeRoutingConfig(min_edge=0.005, min_trade_confidence=0.5))
    runner = BacktestRunner(strategy=strategy, judge=judge, fee_bps=10)

    report = runner.run(
        [
            HistoricalSample(
                features=MarketFeatures(
                    market=PolymarketMarket(
                        market_id="m1",
                        question="Will this resolve yes?",
                        liquidity_usd=20_000,
                        outcomes=["Yes", "No"],
                    ),
                    mid_price=0.50,
                    spread=0.02,
                    liquidity_usd=20_000,
                ),
                resolved_yes_price=1.0,
            )
        ]
    )

    assert report.trade_count == 1
    assert report.total_pnl_usd == 49.9
    assert report.win_rate == 1.0
