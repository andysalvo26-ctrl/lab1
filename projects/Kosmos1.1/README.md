# Kosmos 1.1 — Continuous Runtime Notebook (Prototype)

Kosmos 1.1 is a **local‑first, append‑only, human‑legible runtime** that logs every human+AI interaction to a single living notebook while preserving authorship and tamper evidence. It is designed as the smallest working system that makes **alignment explicit and provable** on a single computer.

## Why This Exists
Most AI chat tools keep history in the cloud or store it in opaque formats. Kosmos 1.1 makes a **local, human‑readable record** the source of truth, so a human and an AI can stay aligned by reading the same living notebook.

## Core Idea (In One Line)
**Every interaction becomes a permanent, human‑readable notebook entry, backed by an append‑only audit log and a verification chain.**

## System Goals
1. **Human‑legible**: the notebook is readable without tooling.
2. **Append‑only**: nothing is deleted; corrections are additive.
3. **Authorship‑clear**: each entry states who authored it.
4. **Verifiable**: a hash chain makes tampering detectable.
5. **Local‑first**: everything lives on your machine.

## File Layout
```
projects/Kosmos1.1/
├─ kosmos11.py
└─ runtime/
   ├─ LIVE_NOTEBOOK.md        # living, human‑readable notebook
   ├─ LIVE_TRANSCRIPT.txt     # verbatim transcript (human‑readable)
   ├─ ledger.ndjson           # raw event stream (every message)
   ├─ turns.ndjson            # paired turns (user + assistant)
   ├─ hashlog.ndjson          # tamper‑evident hash chain
   ├─ VERBATIM.log            # raw, length‑framed verbatim log
   └─ pending_turn.json       # staging buffer for pairing
```

## How It Works
### 1) Raw Ledger (Events)
Every message you log is appended to `ledger.ndjson`. Each event has:
- `ts_iso`, `ts_human`, `role`, `author`, `text`, `thread_id`, `project`

### 2) Paired Turns
Each user message is staged in `pending_turn.json`. When the assistant logs a reply, the pair is written to `turns.ndjson` as a **Turn** (user + assistant). This gives a clean, queryable transcript.

### 3) Live Notebook (Verbatim)
`LIVE_NOTEBOOK.md` is the **single growing document** humans read. It is updated **only when a Turn is completed** and is optimized for readability (use `LIVE_TRANSCRIPT.txt` or `VERBATIM.log` for byte‑exact text).

### 3a) Live Transcript (Verbatim, Human‑Readable)
`LIVE_TRANSCRIPT.txt` is a **simple growing transcript** that contains Human + AI text **verbatim**, separated by headers. This is the easiest file to read when you want the exact words.

### 3b) Verbatim Log (Raw)
`VERBATIM.log` stores the **byte‑exact** Human + AI text with length framing so nothing is lost or altered. This is the definitive “verbatim” stream.

### 4) Tamper Evidence
`hashlog.ndjson` stores a hash chain. Each ledger entry is hashed with the previous hash, so any edit or deletion is detectable.

## Commands (Prototype CLI)
```
python projects/Kosmos1.1/kosmos11.py init
python projects/Kosmos1.1/kosmos11.py log user "hello"
python projects/Kosmos1.1/kosmos11.py log assistant "hi"
printf "exact\nbytes" | python projects/Kosmos1.1/kosmos11.py log user --stdin
printf "reply\nbytes" | python projects/Kosmos1.1/kosmos11.py log assistant --stdin
python projects/Kosmos1.1/kosmos11.py status
python projects/Kosmos1.1/kosmos11.py verify
python projects/Kosmos1.1/kosmos11.py tail 10
python projects/Kosmos1.1/kosmos11.py rebuild-turns --force
python projects/Kosmos1.1/kosmos11.py rebuild-transcript --force
python projects/Kosmos1.1/kosmos11.py rebuild-verbatim --force
python projects/Kosmos1.1/kosmos11.py amend 12 "reason"
```

## Kosmos Surface (Local UI)
Run a local web interface that looks like a normal chat window but logs everything automatically:
```
python projects/Kosmos1.1/kosmos_surface.py --port 8765
```
Then open `http://127.0.0.1:8765` in your browser.

The right panel shows the **live verbatim transcript** from `LIVE_TRANSCRIPT.txt` and updates every 2 seconds.

## Agent Tools (Terminal Access)
Kosmos Surface supports **approved shell commands**. When the model includes a tool block like:
```
```tool shell
ls -la
```
```
you’ll see a **Run** button. Clicking it executes the command locally and logs the output verbatim.

## Quick Start
1. Initialize the runtime:
   - `python projects/Kosmos1.1/kosmos11.py init`
2. Log a human message:
   - `python projects/Kosmos1.1/kosmos11.py log user "We are aligned."`
3. Log an AI reply:
   - `python projects/Kosmos1.1/kosmos11.py log assistant "Acknowledged."`
4. Open `projects/Kosmos1.1/runtime/LIVE_NOTEBOOK.md`.

## UI‑Backed Logging (Verbatim by Default)
When you use `kosmos_surface.py`, every prompt and reply is logged to:
- `projects/Kosmos1.1/runtime/LIVE_TRANSCRIPT.txt`
- `projects/Kosmos1.1/runtime/VERBATIM.log`
- `projects/Kosmos1.1/runtime/ledger.ndjson`

## Design Principles (APS‑Aligned)
- **No interpretation at commitment**: the log records what happened, not whether it was “good.”
- **Irreversibility**: corrections are additive (`amend`), never overwriting.
- **Authorship clarity**: every line declares author and role.

## What This Prototype Proves
- A **single human‑readable notebook** can be the canonical shared state.
- Every interaction can be logged locally, append‑only, and verifiable.
- Alignment can be made **explicit** by making the record the shared ground.

## Known Limitations (Intentional)
- UI is a local web surface, not integrated with the Codex desktop app.
- No encryption yet (local‑only prototype).
- No real‑time sync yet (single‑device runtime).
- This prototype assumes logs are written sequentially; concurrent writes require the built-in lock (added in `kosmos11.py`).

## Next Hardening Steps
1. Add encryption at rest.
2. Add redaction/secret detection before commit.
3. Add real‑time notebook UI with CRDT sync.
