# 03 — Integrity Chain

## Purpose
Make any tampering with the log **detectable**.

## Definition
Each event is hashed with the previous hash:
```
h_i = H(h_{i-1} || event_i)
```
This creates a **tamper‑evident chain**.

## Why this is an invention
Local logs are easy to edit.  
Kosmos turns the log into a **self‑verifying ledger**.

## Design Constraints
- **Simple** enough to run locally.
- **Append‑only** (no rewrites).
- **Auditable** by a human with a single verification command.

## Open Questions
1. Use a linear chain vs Merkle tree?
2. Should checkpoints be signed?
3. How to store and verify external snapshots?

## Research Anchors
- **Certificate Transparency** formalizes append‑only, verifiable logs.  
  https://www.rfc-editor.org/rfc/rfc6962
- **NIST log guidance** emphasizes integrity and accountability.  
  https://csrc.nist.gov/publications/detail/sp/800-92/final
