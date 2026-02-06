# 01 — Ship‑First Invariants

These invariants are the “math” of Ship‑First Systems.  
If a feature violates one, it does not ship.

## Invariant A — **Single Surface**
There is exactly one place the user works.  
No dashboards. No hidden modes. No “advanced” screen.

## Invariant B — **Evidence‑Only State**
The system can only act on what is recorded.  
No assumptions, no hidden memory.

## Invariant C — **Deterministic Build**
Given the same inputs, the output must be reproducible.  
This makes shipping safe and rollback possible.

## Invariant D — **Safe by Default**
All actions are reversible or explicitly confirmed.  
If not, the action does not ship.

## Invariant E — **1‑Step Recovery**
Every failure must present exactly one small next step.  
No stack traces in the primary UI.

---

## Why these work together
- **Single Surface** prevents feature sprawl.
- **Evidence‑Only State** prevents hallucinated behavior.
- **Deterministic Build** enables fast testing and rollback.
- **Safe by Default** keeps trust intact.
- **1‑Step Recovery** keeps non‑technical users calm.
