# quant

Polymarket quantitative strategy research workspace.

This repository is intended for Python-based strategy development, backtesting,
and LLM-assisted judge workflows.

## Architecture

The project separates production-grade batch calls from Cursor-assisted review:

1. `src/polymarket_judge/data/` reads Polymarket Gamma and CLOB data.
2. `src/polymarket_judge/strategies/` emits structured strategy signals.
3. `src/polymarket_judge/judge/` applies rule filters, LLM judges, and ensemble voting.
4. `src/polymarket_judge/backtest/` replays historical markets and reports PnL.
5. `docs/cursor-review-loop.md` defines how to use Cursor free models, Grok, and Fable.
6. `docs/grok-integration.md` explains the xAI API path versus Cursor membership Grok review.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Copy `.env.example` to `.env` and fill only the external API keys you actually use.

To enable programmatic Grok judging, set `XAI_API_KEY` and keep `provider: xai`
in `config/judge.yaml`. Cursor membership Grok access remains an IDE review path,
not a backend API substitute.

## Testing

```bash
pytest
```

## Model usage policy

- Use external APIs for unattended high-volume judge calls.
- Use Cursor free models for code scaffolding, logs, and lightweight review.
- Use Grok 4.5/4.6 in Cursor for strategy planning and medium-volume offline evaluation.
- Use Fable 5 sparingly as the final gate before paper-trading or live-risk changes.
