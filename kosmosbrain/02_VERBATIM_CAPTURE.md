# 02 — Verbatim Capture Protocol

## Purpose
Guarantee that what the human typed and what the system replied are preserved **exactly**, without rewriting, normalization, or interpretation.

## Definition
**Verbatim** means **byte‑exact** capture of message content, including whitespace and newlines.  
The record must support **exact reconstruction** of the original.

## Core Rules (Proposed)
1. **Capture bytes, not “rendered text.”**
2. **Length‑frame each message** so reconstruction is unambiguous.
3. **Never normalize** unless explicitly declared (e.g., CRLF → LF).

## Why this is an invention
Most systems store text **after transformations** (wrapping, trimming, rich‑text parsing).  
Kosmos makes **verbatim capture a first‑class primitive**, so alignment has a stable, provable basis.

## Design Constraints
- The log must be **human‑legible** (transcript).
- The log must be **machine‑verifiable** (length‑framed).
- Both must be **consistent**.

## Open Questions
1. Should we allow optional *display normalization* but retain a raw byte log?
2. Should binary attachments be logged as hashes or as bytes?
3. How do we encode safe quoting without altering the original?

## Research Anchors
- **Log management best practices** (completeness, fidelity).  
  https://csrc.nist.gov/publications/detail/sp/800-92/final
- **Provenance standards** (ensuring records are attributable).  
  https://www.w3.org/TR/prov-o/
