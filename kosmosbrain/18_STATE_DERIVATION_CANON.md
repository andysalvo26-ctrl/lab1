# State Derivation Canon

## Name of the invention
**State Derivation Canon (SDC)**

## The pressure that forced it to exist
Summaries, embeddings, caches, and UI state can drift from the log. If the system can’t be rebuilt, trust fails. The canonical log must be sufficient to reconstruct everything.

## What breaks without it
- Hidden state becomes a second source of truth.
- Bugs become irreproducible.
- Recovery from corruption becomes impossible.

## How it connects (tethers) to at least 3 other inventions
- **Single Surface Invariant**: SDC ensures the surface can be rebuilt.
- **Evidence‑Only Memory**: SDC defines what counts as evidence.
- **Context Budgeter**: SDC enforces deterministic selection.
- **Reversibility Envelope**: SDC provides the mechanics for undo.

## Why this invention reduces user cognitive load
It guarantees stability. Users don’t need to worry about “state getting weird,” because everything can be regenerated from the log.

## Why this invention cannot be safely removed later
Once users rely on recoverability, removing it reintroduces silent failure and corruption. That is catastrophic for a canonical system.
