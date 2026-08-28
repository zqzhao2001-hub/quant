# Cursor Review Loop

Use Cursor models as the research and review layer, not as the high-volume
production trading dependency.

## 1. Free model pass

Run this pass after ordinary code changes:

```text
Review the Python changes for readability, type safety, missing tests, and
obvious runtime errors. Focus on src/polymarket_judge and tests.
```

Expected output:

- Concrete file and line findings.
- Missing tests.
- Any risky assumptions in API parsing or schema validation.

## 2. Local Grok app strategy pass

Use your Grok membership app for medium-volume research and first-pass model
development. Generate a review packet from Python, paste it into the local Grok
app, then save useful findings back into the repo.

```text
Evaluate this Polymarket strategy and judge pipeline for data leakage,
overfitting, weak market assumptions, and fragile prompt design. Assume live
trading is not enabled yet.
```

Expected output:

- Strategy validity risks.
- Backtest leakage risks.
- Prompt or schema changes that reduce hallucination.
- Examples of markets where the judge should HOLD or SKIP.

Use `build_cursor_grok_review_packet` for structured handoff. See
`docs/grok-integration.md` for the local app workflow and the optional future API
interface.

## 3. Fable 5 final gate

Use Fable sparingly before paper-trading promotion or live-risk changes:

```text
Act as the final deployment judge. Decide whether this strategy is safe to move
from offline backtest to paper trading. Review the backtest report, risk flags,
model disagreement cases, and execution guardrails. Return GO, NO-GO, or GO WITH
CONDITIONS.
```

Required evidence:

- Backtest report with sample count, PnL, win rate, skipped markets, and costs.
- Examples of strong model disagreements.
- Confirmation that live credentials are not required for paper trading.
- Budget report for external API judge calls.

## Production boundary

- Use external APIs for unattended batch LLM calls.
- Cache every judge call by prompt hash and market id.
- Log provider, model, tokens, cost, verdict, risk flags, and latency.
- Do not rely on Cursor membership-only Grok access as an API substitute.
