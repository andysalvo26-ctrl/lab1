# 07 — Tool Execution Gate

## Purpose
Allow the AI to act **safely** in the OS while keeping the human in control.

## Definition
The model proposes an action in a **structured tool block**.  
The system requires either:
1. **Explicit human approval**, or  
2. **Automatic execution** if it matches a safe allow‑list.

## Why this is an invention
Most “agent” systems are either **too cautious** or **too dangerous**.  
Kosmos turns tool use into a **trust policy**, not a guess.

## Design Constraints
- **Least privilege** (only safe actions without approval).
- **Full auditability** (every command + output logged).
- **Human override** (always available).

## Open Questions
1. What qualifies as “safe”?
2. Should allow‑lists be global or per‑project?
3. How do we handle long‑running commands?

## Research Anchors
- **Principle of least privilege** (Saltzer & Schroeder).  
  https://web.mit.edu/Saltzer/www/publications/protection/
- **Log management for accountability** (NIST SP 800‑92).  
  https://csrc.nist.gov/publications/detail/sp/800-92/final
