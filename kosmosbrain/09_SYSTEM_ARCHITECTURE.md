# 09 — System Architecture (MVP Shape)

## Purpose
Describe how the inventions interlock **without over‑engineering**.

## Minimal Pipeline (MVP)
1. **Capture**: user + AI messages written to Canonical Log.
2. **Integrity**: append hash chain.
3. **Summarize**: update rolling summary.
4. **Embed**: update state vector.
5. **Inject**: build prompt with summary + recent turns.
6. **Execute**: tool gate for OS actions.

## Data Flow (Simple)
```
User → Canonical Log → Summary/Embedding → Prompt Injection → Model
Model → Canonical Log → Tool Gate → OS → Canonical Log
```

## Why this is an invention
The architecture is **log‑first**, not model‑first.  
This is what makes alignment provable and memory explicit.

## Open Questions
1. How to visualize log + summary + embeddings in one UI?
2. Should tool outputs be embedded or only logged?
3. How to separate “work sessions” vs “projects”?

## Research Anchors
- **Event sourcing** as the backbone.  
  https://martinfowler.com/eaaDev/EventSourcing.html
- **Append‑only transparency logs** as integrity model.  
  https://www.rfc-editor.org/rfc/rfc6962
