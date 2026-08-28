# Reviews Workflow

Use this directory for local model-review handoff.

## Outbox

Generate a Grok review packet:

```bash
grok-review-packet \
  --features path/to/features.json \
  --signal path/to/signal.json \
  --output docs/reviews/outbox/market-review.md
```

Copy the generated Markdown into the local Grok app installed through Edge.

## Inbox

Paste Grok's answer into `docs/reviews/inbox/` if you need a local record.
Generated review Markdown is ignored by git by default because it may contain
proprietary strategy context.

If a review result should become durable project knowledge, summarize it in a
separate committed document or issue instead of committing raw model output.
