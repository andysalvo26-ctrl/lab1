# 04 — Alignment Tether

## Purpose
Force the system to stay aligned with **the same log the human sees**, every time.

## Definition
Every model call is injected with:
1. **Rolling summary** of the canonical log.
2. **Recent verbatim turns** from the log.
3. **Integrity checkpoint hash**.
4. A rule: *“The log is authoritative.”*

## Why this is an invention
Most AI systems use **hidden memory** or implicit context.  
Kosmos makes **alignment explicit and inspectable** by tying the model to the canonical log.

## Design Constraints
- Must be **fast** (bounded tokens).
- Must be **predictable** (same inputs ⇒ same tether).
- Must be **human‑auditable** (exposed in the UI).

## Open Questions
1. How many turns should be included verbatim?
2. How do we handle contradictory user requests?
3. Should the tether include task state or only conversation state?

## Research Anchors
- **Provenance standards** (record → accountability).  
  https://www.w3.org/TR/prov-o/
- **Local‑first principles** (user controls truth locally).  
  https://www.inkandswitch.com/local-first/static/local-first.pdf
