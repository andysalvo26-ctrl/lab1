# Kosmos Core — Single Surface, Canonical Log

Kosmos Core is a **calm, local, single‑surface workspace** that lets a non‑technical user talk in natural language while the system logs everything canonically and can safely act in the local terminal.

## Collapsed Invariants (what survived reduction)
1. **Single Surface** — one screen, one truth.
2. **Evidence‑Only State** — the log is the only source of memory.
3. **Safe Local Execution** — actions are read‑only auto‑run or explicitly confirmed.
4. **Calm Failure** — errors yield one small next step.
5. **Reversibility** — file writes can be undone.

Everything else (summaries, embeddings, extra views, sync) was removed to preserve simplicity.

## What This Is
- A local web app (single screen)
- Natural language input
- A **visible, append‑only canonical log** at `runtime/log.ndjson`
- A tool gate for **read**, **write**, and **safe shell** commands

## What Was Deliberately Left Out
- Hidden memory
- Multiple dashboards
- Cloud sync
- Vector databases
- Automatic execution of risky commands

## Run (one command)
```bash
python3 kosmoscore/app.py
```
Open: `http://127.0.0.1:8765`

## Tool Rules (for the model)
```
```tool read
path/to/file
```

```tool write
path/to/file
<content>
```

```tool shell
ls -la
```
```

## Undo
Use the **Undo Last** button to revert the most recent file write (best‑effort).

## Files
```
kosmoscore/
├─ app.py
├─ ui/
│  ├─ index.html
│  ├─ app.js
│  └─ style.css
└─ runtime/
   ├─ log.ndjson        # canonical append‑only log
   └─ undo/             # backups for reversible writes
```
