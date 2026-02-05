# Axis Context Capsule

## Purpose
Axis is the first Kosmos project; it exists to validate the operating system runtime and demonstrate continuous continuity.

## Current Goal
Run Kosmos end-to-end: start a project, produce an artifact, reboot a new thread, resume without re-explaining.

## Rehydration Protocol (New Thread)
When the user says they want to work on Axis:
1. Read `KOSMOS_RUNTIME/state.json`.
2. Tail the last 30 lines of `KOSMOS_RUNTIME/ledger.ndjson`.
3. Read `projects/Axis/README.md`, then this file, then `projects/Axis/EPISODE_LOG.md`.
4. Respond with:
   - “Axis is active” confirmation
   - the current goal + next actions (from this capsule)
   - one proposed next concrete artifact
5. Ask exactly one question to proceed.

## Key Artifacts
- projects/Axis/README.md
- projects/Axis/CONTEXT_CAPSULE.md
- projects/Axis/EPISODE_LOG.md

## Open Questions
- What is the first concrete artifact we will produce to prove continuity?

## Next Actions
- Define the first deliverable.
- Create the first artifact.
- Test reboot flow by starting a new thread and resuming.

## Last Updated
