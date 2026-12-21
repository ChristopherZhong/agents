# 0023 — Agents platform in the same repository

**Status:** Accepted · 2026-12-21

## Context

The product vision describes the Agents platform: a distributed, policy-driven system for multi-agent work. This repository currently distributes agent conventions as a payload that other repositories sync. The vision needs a home, and the payload has its own invariants: it stays generic, tool-neutral, and is the only distributable surface.

A separate repository was considered. No blocking technical constraint requires one. The cost would be coordination and version skew between the harness and the platform.

## Decision

The Agents platform lives in this repository. The `agents/` payload remains the only distributable surface and stays generic and tool-neutral. Platform code lives outside `agents/` and never enters the payload. The non-goals in `docs/non-goals.md` apply to the payload and its sync distribution, not to the platform.

Revisit this decision if the platform needs a different release cadence, a private deployment surface, a different license or audience, or access control that one repository cannot express.

## Consequences

- One repository to clone, review, self-host, and document.
- Payload validation and sync invariants stay enforced; platform code needs separate validation.
- CI must separate payload checks from platform checks.
- The repository carries two surfaces with different release models. Tags and releases must state which one they cover.
- A future split remains possible without changing the product vision.

## Alternatives rejected

- **Separate repository now:** No technical blocker justifies the coordination cost and version skew yet.
- **Platform assets inside `agents/`:** Breaks payload genericity and ships platform code to consumers.
