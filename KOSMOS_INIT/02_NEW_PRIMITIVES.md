# 02_NEW_PRIMITIVES

Kosmos introduces a small set of primitives that make an open system coherent. These are the atoms. Everything else is a composition.

## Intent
An **Intent** is a structured desire expressed in language. It includes outcome, constraints, and stakes. Intents can be short (“compare these two options”) or deep (“design a launch plan with risks”).

Why it matters: intent is the entry point to action. It turns language into a navigable object the system can track and refine.

Example: “Summarize the regulatory changes affecting payroll in the EU, but do not propose solutions yet.”

## Artifact
An **Artifact** is any durable output: a doc, dataset, code snippet, plan, schema, or summary. Artifacts are first-class; they can be referenced, linked, versioned, and reviewed.

Why it matters: artifacts are the system’s memory. A project without artifacts is a conversation; a project with artifacts is a world.

Example: `Launch_Plan_v1` with sources, status, and open questions.

## Episode
An **Episode** is a bounded work session. It captures what was attempted, what was created, and what remains open. Episodes are lightweight and append-only.

Why it matters: episodes are the unit of continuity when threads are disposable.

Example: “Episode 12: Added stakeholder map, flagged three unknowns, linked two sources.”

## Trail
A **Trail** is the lineage graph connecting intents, episodes, and artifacts. It answers: “How did we get here?”

Why it matters: trails create trust, recoverability, and explainability without requiring perfect memory.

Example: A trail shows that the roadmap came from three research artifacts and a decision note.

## Lens
A **Lens** is a queryable perspective on a project: a filter or view that reveals only what matters for a task.

Why it matters: openness without lenses becomes chaos.

Example: “Lens: Only artifacts tagged `decision` and `risk` from the last 30 days.”

## Context Capsule
A **Context Capsule** is a compact, portable summary of a project’s current state. It is curated, not generated blindly.

Why it matters: capsules replace fragile thread memory. They can be pasted anywhere and still rehydrate the project.

Example: A 400-word capsule summarizing goals, status, key artifacts, and open questions.

## Reality Link
A **Reality Link** is a controlled connection to an external system or source: web, API, filesystem, sensor, or integration.

Why it matters: it turns language into world access while keeping provenance and boundaries visible.

Example: “Reality Link: `github_repo` (read-only), “`regulatory_feed` (daily pull).”

## Contract
A **Contract** is the permission envelope for any tool action. It declares scope, data boundaries, and reversibility.

Why it matters: powerful tools without contracts create invisible risk.

Example: “Contract: read-only web access to `who.int`, no external writes, 1-hour window.”

## Gate
A **Gate** is a required human approval point. It can be attached to an artifact, a tool action, or a project stage.

Why it matters: gates keep openness from becoming runaway automation.

Example: “Gate: approve this draft before generating any public deliverable.”

## State
A **State** is a simple status attached to an artifact or project: `seed`, `draft`, `review`, `accepted`, `archived`.

Why it matters: clarity of status prevents silent drift.

Example: A research summary marked `draft` cannot be used as a source for a public brief without a gate.

---

These primitives are intentionally small. They keep Kosmos open, but they give it bones.
