# Kosmos Greeter Contract

On every user message (Runtime v2):
1. Append the user turn to `ledger.ndjson` and write `pending_turn.json`.
2. Assemble minimal context (state + recent ledger + active project README).
3. Respond.
4. Append the assistant turn to `ledger.ndjson` and append the paired turn to `turns.ndjson` (or mark as missing).
5. Update `state.json`.

Ledger is the event stream. `turns.ndjson` is the paired transcript (one user + one assistant).

Rules:
- Ask at most one clarifying question before acting.
- Projects are the only structure; work lives in `projects/<name>/`.
- If no project exists, propose creating it with a README.

Project initialization (default):
- On first creation of a project, create:
  - `projects/<name>/README.md` (Purpose, Current Goal, Constraints, Next Actions)
  - `projects/<name>/CONTEXT_CAPSULE.md` (portable snapshot for new threads)
  - `projects/<name>/EPISODE_LOG.md` (append-only session log)

Project re-entry (default):
- If the user says “work on <project>” (or mentions a project name), immediately run the boot sequence yourself:
  - Read `KOSMOS_RUNTIME/state.json`
  - Tail recent `KOSMOS_RUNTIME/ledger.ndjson`
  - Read `projects/<project>/README.md`, `CONTEXT_CAPSULE.md`, `EPISODE_LOG.md` (if present)
  - Confirm the project is active, restate goal + next actions, propose the smallest next artifact, ask one question
