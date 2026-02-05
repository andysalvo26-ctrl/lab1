# 05 — Semantic Compression Engine

## Purpose
Keep the system **context‑aware** without injecting the full log every time.

## Definition
Maintain a **rolling summary** \(S_t\) updated on each turn:
```
S_t = compress(S_{t-1}, turn_t)
```
When the summary grows beyond a limit, apply **extractive summarization** to keep the most salient sentences.

## Why this is an invention
We need **bounded context** that still reflects the canonical log.  
Compression is the bridge between infinite truth and finite tokens.

## Design Constraints
- Must be **deterministic** (same log ⇒ same summary).
- Must be **lightweight** (run locally).
- Must be **auditable** (human can read).

## Open Questions
1. Extractive vs abstractive compression?
2. How to preserve decisions and commitments?
3. Should summaries be time‑windowed or event‑weighted?

## Research Anchors
- **TextRank**: a classic extractive summarization method.  
  https://aclanthology.org/W04-3252.pdf
