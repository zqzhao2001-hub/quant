# Grok Integration

Current assumption: you have Grok membership through the local Grok web app
installed with Edge, but you do not have xAI API access.

That means Grok is a manual or semi-automatic review tool, not an unattended
backend judge. The code should generate review packets that you paste into the
local Grok app, then you save useful conclusions back into the repo.

## Primary path: local Grok app handoff

Use this path for medium-volume strategy review.

```python
from polymarket_judge.review import build_cursor_grok_review_packet

packet = build_cursor_grok_review_packet(
    signal=signal,
    features=features,
    verdict=ensemble_verdict,
    backtest_report=backtest_report,
)
print(packet)
```

Workflow:

1. Generate the review packet from Python.
2. Copy the Markdown packet into the local Grok app.
3. Ask Grok to return `APPROVE_FOR_RESEARCH`, `REQUEST_CHANGES`, or
   `REJECT_FOR_TRADING`.
4. Save important responses under `docs/reviews/` or copy the required changes
   into issues/tasks.
5. Use Fable 5 only for the final paper-trading or live-risk gate.

Recommended Grok prompt is already included in the generated packet.

Command-line usage:

```bash
grok-review-packet \
  --features path/to/features.json \
  --signal path/to/signal.json \
  --verdict path/to/verdict.json \
  --backtest path/to/backtest.json \
  --output docs/reviews/outbox/market-review.md
```

## Current config

```yaml
models:
  strong:
    provider: local
    model: strong-heuristic
  cursor_grok_review:
    provider: cursor
    model: grok-membership
    usage: manual_strategy_review_only
```

The `strong` judge stays local by default so unattended runs do not pretend to
call Grok. The `cursor_grok_review` entry records that Grok is used through your
local membership app.

## Optional future path: xAI API

Keep the API interface as a future option only. If you later get an xAI API key,
you can switch a judge role to:

```yaml
models:
  strong:
    provider: xai
    model: <model-available-to-your-xai-api-account>
    api_key_env: XAI_API_KEY
    base_url: https://api.x.ai/v1
```

The factory will then build an OpenAI-compatible chat completions client.
Without `XAI_API_KEY`, it falls back to a deterministic local heuristic judge.

## Direct prompt for the local app

```text
Evaluate this Polymarket strategy and judge pipeline for data leakage,
overfitting, weak market assumptions, and fragile prompt design. Focus on:
1. whether the signal uses any future information,
2. whether the judge should escalate or HOLD,
3. whether the prompt/schema can reduce hallucinated confidence,
4. whether the backtest evidence is enough for paper trading.
```

## Practical routing

- Cheap/high-volume: external API or local heuristic.
- Medium strategy review: local Grok membership app via review packet.
- Programmatic Grok judge: disabled unless you later add xAI API access.
- Final gate: Cursor Fable 5, manual review only.
