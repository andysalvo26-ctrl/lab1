# ShipFirst v2.5 — Company Brain Brief

Local, one‑screen web app that turns a website into **three monetizable artifacts** (PDF-first; Markdown/HTML for fallback).

## Run (one command)
```bash
cd /Users/andysalvo_1/Documents/GitHub/lab1
python3 shipfirstv2/app.py
```
Open: `http://127.0.0.1:8765`

## URL input
You can paste `yourcompany.com` or `https://yourcompany.com` — the app will normalize it.

## LLM enhancement (OpenAI)
Set `OPENAI_API_KEY` before running, or store it in `shipfirstv2/runtime/secret.env`.

Example:
```bash
export OPENAI_API_KEY="sk-..."
python3 shipfirstv2/app.py
```

Permanent local key file:
```bash
mkdir -p shipfirstv2/runtime
printf 'OPENAI_API_KEY=sk-...\n' > shipfirstv2/runtime/secret.env
chmod 600 shipfirstv2/runtime/secret.env
python3 shipfirstv2/app.py
```

## What it does
- Crawls a website (home + about/pricing/services if found)
- Optionally pulls external sources (LinkedIn/Crunchbase/etc.) when available
- Generates **three artifacts**:
  1) **Company Brain Brief** (dual‑legible, evidence‑grounded)
  2) **Fundraise Memo** (investor‑ready narrative)
  3) **90‑Day Growth Plan** (execution roadmap)
- Exports **PDF** (and Markdown/HTML for fallback) if `pandoc` exists

## Files
```
shipfirstv2/
├─ app.py
├─ ui/
│  ├─ index.html
│  ├─ style.css
│  ├─ app.js
│  ├─ pack.css
│  └─ assets/
│     └─ logo.svg
├─ output/
└─ runtime/
   └─ log.ndjson
```

## Branding
Replace `shipfirstv2/ui/assets/logo.svg` with your logo file if desired.
