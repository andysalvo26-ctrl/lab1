# 06_MEMORY_WITHOUT_MEMORY

## Threads Are Disposable
Kosmos assumes conversations are temporary. Continuity comes from artifacts, trails, and context capsules. The system never pretends to “remember.” It preserves what matters and discards what doesn’t.

## The Continuity Stack
1. **Artifacts** are the durable record.
2. **Episodes** capture each session’s intent and outcomes.
3. **Trails** link artifacts to the intents and episodes that produced them.
4. **Context Capsules** provide a small, portable state summary.

This stack creates memory without storing the full thread.

## Context Capsules
A Context Capsule is curated, not auto-generated. It includes:
- Project goal and scope
- Current status (what is true now)
- Key artifacts and their handles
- Open questions and risks

Capsules are updated at the end of an Episode and can be pasted anywhere to rehydrate a project.

## Compression Without Amnesia
Kosmos compresses by design but does not erase.

Mechanism:
- Long conversations are summarized into Episodes.
- Episodes update Trails.
- Trails point to Artifacts.
- Artifacts are never discarded unless explicitly archived.

This keeps the system small without losing the ability to reconstruct history.

## Retrieval With Lenses
Instead of loading everything, Kosmos retrieves through Lenses.

Examples:
- “Lens: show only decision artifacts since July.”
- “Lens: open the most-referenced sources.”
- “Lens: show risks tagged ‘regulatory.’”

This avoids context overload while still maintaining continuity.

## Mini Scenario
A team runs a six-week research sprint. Each week:
- A new Episode is logged.
- A Capsule is updated.
- The Trail links sources to conclusions.

Two months later, a new teammate joins. They read the Capsule, open the top three artifacts, and can contribute within an hour. No chat history required.

## Speculative: Automated Capsule Drafts
Speculative idea: the system drafts a capsule after each Episode, but requires human confirmation before it becomes canonical.

Mechanism to make this real:
- Draft capsule includes confidence markers.
- Human edits and approves.
- Approved capsule replaces the previous one.

Test later: compare drift between human-only capsules and assisted capsules over ten sessions.
