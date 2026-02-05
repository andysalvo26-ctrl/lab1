# 03_LANGUAGE_AS_UI

## Navigation Without Menus
Kosmos treats language as the navigation layer. You move by naming intent and pointing at artifacts.

Mechanism:
- Every artifact has a stable handle (a short, human-readable name).
- Verbs are first-class: `open`, `compare`, `summarize`, `trace`, `revise`.
- A quick “show me” reveals handles you can reference without remembering file paths.

Example:
“Open the latest regulatory summary and compare it to the April snapshot.”

The system resolves `regulatory_summary_latest` and `regulatory_summary_2026_04`, then offers a comparison view and a draft difference artifact.

## Questions Without Friction
Kosmos asks only the smallest clarifying questions that change the outcome. It avoids multi-question forms and instead uses inline disambiguation.

Mechanism:
- The system detects ambiguity and offers a single-choice fork.
- If stakes are low, it proceeds with a default and marks the assumption.
- If stakes are high, it pauses and asks explicitly.

Example:
“You said ‘publish.’ Do you mean create a public artifact or just finalize a draft?”

## Avoiding Misalignment
Language is flexible, so misalignment is inevitable. Kosmos makes alignment visible instead of pretending it is solved.

Mechanism:
- It surfaces its assumptions as a short list before acting.
- It shows the exact artifacts and sources it plans to use.
- It flags irreversible actions with a Gate by default.

Example:
“Assumptions:
1. Use the Q4 dataset as the baseline.
2. Include only jurisdictions tagged ‘active.’
3. Output format: two-page brief.
Proceed?”

## Staying Fast and Playful
Language interfaces can feel heavy if every action is a formal request. Kosmos keeps a fast loop with lightweight commands and previews.

Mechanism:
- “Glance” commands for quick answers: `glance risks`, `glance progress`.
- Shortcuts for iterative work: `revise for clarity`, `tighten`, `expand with evidence`.
- Autocomplete for handles and verbs to reduce typing.

Example:
“Glance: what changed since last week.”

Kosmos produces a compact delta artifact and offers to pin it to the project front.

## Mini Scenario: Language as Control Surface
User: “Map the stakeholders for the grant proposal.”

Kosmos:
- Creates `stakeholder_map_draft`.
- Asks: “Do you want internal, external, or both?”
- User: “Both.”
- Kosmos updates the map and offers a `stakeholder_contact_list` artifact, but places a Gate before creation because it touches personal data.

Language is the UI, but gates, handles, and assumptions keep it safe and legible.
