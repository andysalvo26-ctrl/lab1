# 06 — Real‑Time Embedding (Local, Math‑Only)

## Purpose
Maintain a lightweight **semantic state vector** of the log without external services.

## Definition
Each turn is mapped to a fixed‑length vector using **feature hashing**:
```
v = normalize(hash(token) → index, sign)
```
Then blended into the running state with an exponential moving average:
```
S_t = normalize((1-α) S_{t-1} + α v_t)
```

## Why this is an invention
We need **meaning** without a heavy vector DB or external embedding APIs.  
Hashing‑based embeddings are fast, local, and deterministic.

## Design Constraints
- **Deterministic** (no randomness).
- **Small memory footprint**.
- **CPU‑only**.

## Open Questions
1. What embedding dimension is “enough”?
2. Should the vector be per‑thread or global?
3. Should we include tool output in the embedding?

## Research Anchors
- **Feature hashing** (the hashing trick).  
  https://people.eecs.berkeley.edu/~brecht/papers/07.ian.hacking.pdf
