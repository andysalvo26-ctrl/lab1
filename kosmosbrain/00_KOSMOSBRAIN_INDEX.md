# Kosmos Brain — Index (v0)

## Product Sentence (current best)
**Kosmos is a live, canonical workspace where new technology and code and mathematics are arranged simply (but newly) so the system can keep canonical track of itself in a way that is extremely legible to both human operators and the system.**  
Scope now: **single‑operator productivity space**.  
Scope later: **local‑first with optional cloud collaboration**.

---

## The 10 Inventions We Must Define (Not Build Yet)
1. **Canonical Log Primitive** — the append‑only, verbatim source of truth.
2. **Verbatim Capture Protocol** — byte‑exact capture rules (no interpretation).
3. **Integrity Chain** — tamper‑evident log hashing.
4. **Alignment Tether** — enforce “log‑as‑truth” in every prompt.
5. **Semantic Compression Engine** — rolling, bounded summary.
6. **Real‑Time Embedding** — lightweight local semantic vector state.
7. **Tool Execution Gate** — safe, audited action layer.
8. **Local‑First Sync** — eventual, cooperative extension (future).
9. **Replayable Runtime** — rebuild full state from log.
10. **Product Surface** — the human‑legible UI that shows the log always.

Each invention is defined in one document below.

---

## Document Map
- `01_CANONICAL_LOG.md`
- `02_VERBATIM_CAPTURE.md`
- `03_INTEGRITY_CHAIN.md`
- `04_ALIGNMENT_TETHER.md`
- `05_SEMANTIC_COMPRESSION.md`
- `06_REALTIME_EMBEDDING.md`
- `07_TOOL_GATE.md`
- `08_LOCAL_FIRST_SYNC.md`
- `09_SYSTEM_ARCHITECTURE.md`

---

## Design North Stars (Non‑Negotiables)
- **Verbatim truth**: the log is the reality, not a summary.
- **Human‑legible**: any operator can open the log and understand it.
- **Provable integrity**: edits are detectable.
- **Local‑first**: works offline; cloud is optional later.
- **Rebuildable**: the log alone can reconstruct the system.

---

## Research Anchors (Why these matter)
We are not guessing. We are recombining proven primitives:
- **Event sourcing / append‑only systems** (canonical log) — Martin Fowler.  
  https://martinfowler.com/eaaDev/EventSourcing.html
- **Tamper‑evident append‑only logs** — Certificate Transparency (RFC 6962).  
  https://www.rfc-editor.org/rfc/rfc6962
- **Log management as security infrastructure** — NIST SP 800‑92.  
  https://csrc.nist.gov/publications/detail/sp/800-92/final
- **Local‑first principles** (future sync) — Ink & Switch.  
  https://www.inkandswitch.com/local-first/static/local-first.pdf
