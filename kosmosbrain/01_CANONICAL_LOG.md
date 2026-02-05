# 01 — Canonical Log Primitive

## Purpose
Define the **single source of truth** for Kosmos: an append‑only, human‑legible, verbatim log of every interaction and action.

## Definition
**Canonical Log** = the ordered list of events \(E_1, E_2, ..., E_n\) where each event is **verbatim** and **append‑only**.  
Everything else (summary, embeddings, UI state) is derived from this log.

## Why this is an invention (in this context)
Many systems **store logs**, but they do not **treat logs as the truth**.  
Kosmos inverts this: the log is the world, everything else is a view.

## Design Constraints
- **Append‑only**: never overwrite or delete.
- **Total order**: each event has a line number + timestamp.
- **Human‑legible**: a person can read it without tools.
- **Deterministic replay**: full system state can be rebuilt from it.

## Non‑Goals (for now)
- Perfect compression or deduplication.
- Cloud sync (later).
- Encryption (later).

## Key Design Decisions (to be decided later)
1. **Event schema**: minimal vs rich fields.
2. **Log format**: NDJSON vs plain text vs hybrid.
3. **Timestamp authority**: system time vs monotonic clock.

## Research Anchors
- **Event sourcing** as a proven pattern for canonical logs.  
  https://martinfowler.com/eaaDev/EventSourcing.html
- **Security log guidance** (append‑only properties, accountability).  
  https://csrc.nist.gov/publications/detail/sp/800-92/final
- **Append‑only transparency logs** (formal integrity).  
  https://www.rfc-editor.org/rfc/rfc6962
