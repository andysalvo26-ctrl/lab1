# 09_RISKS_AND_ANTIDOTES

Openness and power are the core strengths of Kosmos, but they are also the core risks. The antidotes must be minimal and human-friendly.

## Drift
Risk: The project slowly changes direction without anyone noticing.

Antidotes:
- Context Capsules that state goals and scope in plain language.
- Episodes that log intent and outcomes for each session.
- A lightweight “goal check” before high-impact actions.

## Sprawl
Risk: The project grows into an unmanageable mess of artifacts.

Antidotes:
- Lenses that hide everything except what matters for the current intent.
- States like `draft`, `accepted`, and `archived` to reduce ambiguity.
- A default rule: no more than three new artifacts per intent unless explicitly expanded.

## Hallucination and False Coherence
Risk: The system produces plausible output that is wrong or unsupported.

Antidotes:
- Require sources for factual claims and attach them to artifacts.
- Mark speculative sections explicitly.
- Provide a “verify” lens that surfaces unsupported statements.

## Overreach by Tools
Risk: Tools act beyond what the user intended or in ways that are hard to reverse.

Antidotes:
- Contracts with explicit scope and expiration.
- Gates before any external write.
- A “dry run” mode for Actors by default.

## Privacy Leakage
Risk: Sensitive data is pulled into artifacts or sent to external tools.

Antidotes:
- Data classification tags on artifacts.
- Contracts that forbid external sharing unless explicitly approved.
- A redaction step before publication.

## Dependency Traps
Risk: The project becomes dependent on the system in ways that are hard to export or audit.

Antidotes:
- Artifacts are stored in open formats (Markdown, JSON, CSV).
- Trails are human-readable and exportable.
- Context Capsules are plain text and portable.

## Trust Decay
Risk: Users stop reviewing output because it “usually works.”

Antidotes:
- Gates for high-stakes actions.
- A rotating “trust check” reminder on major outputs.
- Clear confidence markers on system-generated artifacts.

## Automation Harm
Risk: The system triggers actions that have real-world consequences without adequate human oversight.

Antidotes:
- Require explicit human approval for external actions.
- Audit trails that show who approved what and why.
- Time-bound Contracts that prevent lingering permissions.

Kosmos stays open by keeping its antidotes simple. The goal is not perfect safety; it is legible, reversible power.
