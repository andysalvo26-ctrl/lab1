# 05 — Repo Agent Pattern (IDE‑Like, Without Becoming an IDE)

## Goal
Let a non‑technical user “talk to the repo” without exposing engineering complexity.

## Pattern
- User describes outcome in natural language.
- System translates into **read → plan → write → run** steps.
- Each step is logged and undoable.

## Non‑Negotiables
- Never expose raw commands unless requested.
- Always show progress in plain language.
- Always provide one “Undo last change” button.

## Why this is shippable
It keeps the system small: no editor, no workspace panes, no file tree.  
Just one conversation that can act safely.
