# 05 Tooling and Contracts

## Tools Extend Intent
Tools are how language touches the world. They are not features; they are controlled actions.

## Tool Types
- **Collectors:** pull information into artifacts.
- **Transformers:** reshape artifacts into new forms.
- **Actors:** make changes in external systems.
- **Watchers:** monitor and report changes.
- **Makers:** generate new artifacts or code.

## Reality Links
A Reality Link specifies the external system being touched, such as a website, repo, or data feed.

## Contracts
Contracts define how a tool may act: scope, limits, reversibility, and duration. Contracts prevent silent overreach.

## Gates
Any external write or irreversible action requires a Gate. The default is to pause and ask for approval.

## Provenance
Every tool action updates an artifact with what it used and what it changed. This keeps actions legible and reviewable.

## Grounding Notes (External)
- Structured tool invocation via schemas and function calling is a common pattern for connecting models to tools. Source: OpenAI Structured Outputs documentation.
- Provenance as a formal concept is defined by W3C PROV to describe how data is produced and by whom. Source: W3C PROV.
