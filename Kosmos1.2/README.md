# Kosmos 1.2 — Canonical Log + Live Alignment

Kosmos 1.2 is a **local-first, append-only, verbatim runtime** that sits on top of Codex. It adds a live, human-readable log panel and a mathematical “alignment core” that keeps Codex tethered to the same canonical record you see.

## What’s New vs 1.1
- **Live verbatim log panel** always visible in the UI.
- **Alignment core**: rolling summary + hashing-based embedding updated every turn.
- **Prompt injection**: Codex always receives the current canonical log state.
- **Approved terminal tools**: AI can propose shell commands with Run buttons.

## File Layout
```
Kosmos1.2/
├─ kosmos12_runtime.py
├─ kosmos_surface.py
├─ ui/
│  ├─ index.html
│  ├─ app.js
│  └─ style.css
└─ runtime/
   ├─ LIVE_TRANSCRIPT.txt      # verbatim natural language log
   ├─ LIVE_NOTEBOOK.md         # readable notebook
   ├─ VERBATIM.log             # byte-exact length-framed log
   ├─ ledger.ndjson            # raw event stream
   ├─ turns.ndjson             # paired turns
   ├─ hashlog.ndjson            # tamper-evident hash chain
   ├─ state.json               # rolling summary + embedding
   └─ pending_turn.json
```

## Quick Start (Mac)
```bash
python3 Kosmos1.2/kosmos12_runtime.py init
python3 Kosmos1.2/kosmos_surface.py --port 8765 --codex-bin /Applications/Codex.app/Contents/Resources/codex --codex-home /Users/andysalvo_1/Documents/GitHub/lab1/.codex_home
```
Open: `http://127.0.0.1:8765`

## How It Works (Algorithms)

### 1) Verbatim Capture (byte-truth)
Each message is stored as raw bytes with a length frame:
```
len(m_i) || m_i
```
This makes the log **exactly reconstructable**.

### 2) Append-only + Hash Chain (integrity)
Each ledger entry is chained:
```
h_i = H(h_{i-1} || entry_i)
```
Any edit breaks the chain.

### 3) Rolling Summary (semantic tether)
We keep a bounded, natural-language summary:
1. Combine existing summary + new turn.
2. If too long, run extractive compression:
   - tokenize
   - score sentences by word frequency
   - keep highest scoring sentences within the limit

### 4) Real-time Embedding (local, math-only)
Each turn gets a hashing-based vector:
```
v = normalize(hash(token) -> index, sign)
```
Then blended into the state with EMA:
```
S_t = normalize((1-α) S_{t-1} + α v_t)
```

### 5) Prompt Injection (alignment)
Every Codex call includes:
- the rolling summary
- the most recent verbatim turns
- the current hash checkpoint

This forces Codex to stay tethered to the same canonical log you see.

## Agent Tools (Terminal Access)
If the assistant outputs:
```
```tool shell
mkdir brainstorm
```
```
you’ll see a **Run** button. Click to execute locally. Output is logged verbatim.

## Runtime Commands
```bash
python3 Kosmos1.2/kosmos12_runtime.py status
python3 Kosmos1.2/kosmos12_runtime.py state
python3 Kosmos1.2/kosmos12_runtime.py context
python3 Kosmos1.2/kosmos12_runtime.py verify
```

## Notes
- The UI is local and uses the Codex CLI under the hood.
- If Codex fails to connect, you’ll see the error in chat and in the log.
