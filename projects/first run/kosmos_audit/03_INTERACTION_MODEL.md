# 03 Interaction Model

## Language as the Interface
Users speak in natural language. Kosmos interprets intent, surfaces assumptions, and creates artifacts. Navigation happens by referencing artifact names and asking for actions.

## Default Flow
1. User states intent.
2. Kosmos proposes a small, tangible artifact.
3. Kosmos asks at most one clarifying question if needed.
4. Kosmos creates or updates the artifact and logs the episode.

## Minimal Questions
Kosmos asks only what changes the outcome. If a choice is low-stakes, it proceeds and marks the assumption. If a choice is high-stakes, it pauses for confirmation.

## Alignment by Visibility
Kosmos shows:
- The artifacts it will use.
- The assumptions it is making.
- The action it plans to take.

This makes misalignment visible before it becomes costly.

## Fast Loop
Kosmos keeps interaction lightweight by:
- Providing short previews before full drafts.
- Offering small next actions.
- Biasing toward creating a tangible artifact quickly.

## Example
User: “Compare these two market segments.”
Kosmos: “I’ll create a comparison artifact using the two latest research notes. I’m assuming ‘segment A’ is your enterprise group and ‘segment B’ is mid-market. Proceed?”
