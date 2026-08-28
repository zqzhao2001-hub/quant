# Grok Integration

There are two different Grok paths in this project. Keep them separate.

## Path A: Programmatic Grok judge through xAI API

Use this path for unattended batch jobs, backtests, and paper-trading gates.

Requirements:

- `XAI_API_KEY` in `.env`
- `provider: xai` in `config/judge.yaml`
- A model name available to your xAI API account

Current config example:

```yaml
models:
  strong:
    provider: xai
    model: grok-4
    api_key_env: XAI_API_KEY
    base_url: https://api.x.ai/v1
```

The code builds this as an OpenAI-compatible chat completions client:

```python
from polymarket_judge.judge import build_orchestrator_from_config

judge = build_orchestrator_from_config("config/judge.yaml")
verdict = judge.evaluate(signal, features)
```

If `XAI_API_KEY` is missing, the factory falls back to a deterministic local
heuristic judge so tests and local development still run.

## Path B: Cursor membership Grok review

Use this path for medium-volume research and model-development review inside
Cursor. This is not a backend API path.

Recommended prompt:

```text
Evaluate this Polymarket strategy and judge pipeline for data leakage,
overfitting, weak market assumptions, and fragile prompt design. Focus on:
1. whether the signal uses any future information,
2. whether the judge should escalate or HOLD,
3. whether the prompt/schema can reduce hallucinated confidence,
4. whether the backtest evidence is enough for paper trading.
```

Save useful Grok findings as markdown under `docs/reviews/` or as issue notes,
then use Fable 5 only for the final gate.

## Practical routing

- Cheap/high-volume: external API or local heuristic.
- Medium strategy review: Cursor Grok 4.5/4.6 manually in the IDE.
- Programmatic strong judge: xAI API if you have `XAI_API_KEY`.
- Final gate: Cursor Fable 5, manual review only.
