# 05_TOOLING_AS_WORLD_ACCESS

## Tools Are World Access, Not Features
In Kosmos, tools are how language touches the world. They are not add-ons; they are the hands of the system. The goal is not to have many tools, but to have tools that are legible, safe, and composable.

## Tool Taxonomy
Kosmos treats tools as a small set of types, each with clear behavior.

**Collectors**
Pull information into artifacts. Example: web scraping, PDF extraction, database reads.

**Transformers**
Convert artifacts into new forms. Example: summarize a report, turn notes into a plan, convert a spreadsheet to a chart.

**Actors**
Make changes in external systems. Example: create a GitHub issue, send a message, update a CMS.

**Watchers**
Monitor and report changes. Example: alert when a regulation changes, watch a repo for new releases.

**Makers**
Generate new artifacts or code to support work. Example: create a data model, generate a script, draft a policy.

## Reality Links and Contracts
Every tool runs through a Reality Link and a Contract.

- **Reality Link** defines what system is being touched.
- **Contract** defines how it can be touched: scope, limits, reversibility.

This makes power explicit. It is the opposite of silent automation.

Example:
Reality Link: `fda_updates` (public site, daily scrape)
Contract: read-only, max 50 pages, source URLs preserved

## Safe and Legible by Default
Kosmos avoids the “agent did something and I don’t know what” problem.

Safety mechanisms:
- Every tool action creates or updates an artifact with provenance.
- Actions that modify external systems require a Gate.
- Actions are reversible by default when possible (drafts, staging, test modes).
- Contracts expire unless renewed, preventing infinite permissions.

## Mini Scenario: Tooling in Practice
Intent: “Check if any payroll regulations changed this week, and draft a summary.”

Kosmos:
- Uses a Collector to pull updates through a Reality Link.
- Produces a `weekly_regulatory_delta` artifact with source URLs.
- Uses a Transformer to draft a summary with citations.
- Proposes an Actor action to send the summary to stakeholders, but places a Gate before sending.

## Sensors and External Actions (Speculative)
Speculative idea: allow sensors and event streams as Reality Links, so physical or operational signals can enter a project.

Mechanism to make this real:
- Require explicit Contracts with sampling rates and data retention rules.
- Enforce a “no silent action” rule: sensors can inform, but Actors still require Gates.

Test later: start with simulated sensors (log files, status APIs) before physical devices.
