# Kosmos Runtime v2

## Why v1 felt broken
The v1 ledger only captures what the runtime explicitly appends. That means it can miss things if logging is skipped, paused, or interrupted. A “real” runtime must guarantee that every *sent* user message and every assistant reply becomes durable state.

## v2 Goal
Make the chat itself an artifact stream: every user+assistant pair becomes a **Turn** that is persisted, checkable, and reconstructable.

## New Primitive: Turn
A **Turn** is the atomic pair: one user message + one assistant reply. Turns are append‑only, hashable, and auditable.

## v2 Mechanics (File-Level)
- `ledger.ndjson` → raw event stream (every message).
- `pending_turn.json` → staging buffer for the latest user turn.
- `turns.ndjson` → paired transcript (Turn objects).
- `transcript.md` → human-readable growing document (append-only Turn transcript).
- `state.json` → minimal runtime state (`log_mode`, `turn_seq`, `expected_next_role`).

## Integrity
- `verify` checks alternating roles, pending turns, and turn status counts.
- `amend <line> "reason"` marks a bad ledger line as superseded (append‑only repair).
- `rebuild-turns --force` regenerates `turns.ndjson` from the ledger if needed.
- `rebuild-transcript --force` regenerates `transcript.md` from `turns.ndjson`.

## CLI Additions
- `log user|assistant <text> [--project P] [--thread T]`
- `verify`
- `amend <line> "reason"`
- `rebuild-turns --force`
- `rebuild-transcript --force`

## Mapping to the 10 Kosmos Ideas
1. **Core Idea** — Language creates durable state; Turns make the conversation itself durable.
2. **New Primitives** — Turn joins Intent/Artifact/Episode/Trail as a minimal atom.
3. **Language as UI** — `log`, `verify`, `rebuild-turns` are language‑level controls.
4. **Projects as Worlds** — Turns are scoped to projects and become navigable history.
5. **Tooling as World Access** — Logging is a tool with an explicit contract: no silent gaps.
6. **Memory Without Memory** — Turns are raw memory; Episodes and Capsules remain the curated memory.
7. **Feeling of Kosmos** — Calm, readable continuity; no re‑explaining.
8. **Kosmos vs Everything** — Not a chat log, but an audited artifact stream.
9. **Risks & Antidotes** — Missing logs are surfaced by `verify` and pending‑turn checks.
10. **MVP Shape** — Small, true to the soul: log every turn, then build artifacts.

## What v2 Enables Next
- Clean Episodes built from Turn slices
- Trustable Trails linking Turns → Artifacts
- Real continuity across disposable threads
