# Kosmos Runtime Boot

For a new thread:
1. Read `KOSMOS_RUNTIME/state.json`.
2. Tail the last 30 lines of `KOSMOS_RUNTIME/ledger.ndjson`.
3. If present, check `KOSMOS_RUNTIME/turns.ndjson` for paired turns.
4. If `active_project` is set, read `projects/<active_project>/README.md`.
5. If present, read `projects/<active_project>/CONTEXT_CAPSULE.md` and `projects/<active_project>/EPISODE_LOG.md`.
6. Greet the user with one question.
7. Never require the user to paste context.

CLI:\n- `python3 KOSMOS_RUNTIME/kosmos.py status`\n- `python3 KOSMOS_RUNTIME/kosmos.py tail 30`\n- `python3 KOSMOS_RUNTIME/kosmos.py boot`\n- `python3 KOSMOS_RUNTIME/kosmos.py verify`
