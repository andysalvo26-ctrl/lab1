# 03 — Secure Actions Without Heavy Security

## Goal
Make local actions **safe enough to ship fast** without building an enterprise security stack.

## The “Safe Action Set”
Only these can run automatically:
- read file
- write file (with undo)
- safe shell (allow‑list)

Anything else requires explicit confirmation.

## Minimal Safety Proofs
- **Undo Token** for every write
- **Action Log** for every execution
- **One-Step Error** when something fails

## Why this is shippable
Security is not an add‑on; it is a constrained **allow‑list**.  
This keeps the system safe without slowing shipping.
