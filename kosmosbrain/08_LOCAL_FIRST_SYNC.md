# 08 — Local‑First Sync (Future Layer)

## Purpose
Extend Kosmos from a single‑operator system into a **cooperative workspace** without losing local ownership.

## Definition
Local‑first means:
- The system works **offline**.
- The user owns the data locally.
- Sync is optional, not required.

## Why this is an invention
Most collaboration tools are **cloud‑first**.  
Kosmos treats the local log as canonical and syncs **from** it, not **to** it.

## Design Constraints
- **Eventual consistency** without confusing users.
- **Conflict handling** must be human‑legible.
- **No loss of provenance**.

## Open Questions
1. CRDTs vs operational transforms?
2. How to represent conflicts in the canonical log?
3. Should external sync be a separate “ledger stream”?

## Research Anchors
- **Local‑first software** principles (Ink & Switch).  
  https://www.inkandswitch.com/local-first/static/local-first.pdf
- **CRDTs** as a replication strategy (Shapiro).  
  https://www.microsoft.com/en-us/research/video/crdts-a-profound-change-in-replication-technology/
