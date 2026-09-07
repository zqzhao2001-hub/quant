# quant

Polymarket quantitative strategy research workspace.

This repository is intended for Python-based strategy development, backtesting,
and LLM-assisted judge workflows.

## Architecture

The first version separates strategy research from model judgment:

- `src/quant_judge/strategies/`: strategy signal generators
- `src/quant_judge/judge/`: rule prefilters, LLM judge schemas, and ensemble routing
- `src/quant_judge/data/polymarket/`: Polymarket data adapters
- `src/quant_judge/backtest/`: historical replay and evaluation
- `src/quant_judge/execution/`: paper trading and execution gates

Cursor models are intended for research, review, and final approval workflows.
High-volume unattended judge calls should use external APIs with explicit
budgeting, logging, caching, and rate limits.

## Grok Integration

Programmatic Grok calls use the xAI API, not the Grok model bundled inside a
Cursor subscription.

1. Create an API key in the xAI console.
2. Copy `.env.example` to `.env`.
3. Set `XAI_API_KEY`.
4. Use `quant_judge.judge.grok.GrokJudge` inside an `EnsembleJudge`.

The default adapter targets `grok-4.6` through `https://api.x.ai/v1`. Cursor's
Grok 4.5/4.6 should stay in the manual research and review loop unless Cursor
explicitly exposes those models through an API available to your account.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```
