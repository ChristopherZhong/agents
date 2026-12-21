# Non-Goals

Explicit scope boundaries for the `agents/` payload and its sync distribution.
A request outside these is out of scope until a decision changes them. These
boundaries do not limit the Agents platform, which lives outside the payload in
this repository. See `docs/adr/0023-agents-platform-in-same-repository.md`.

## No agent runtime in the payload

The `agents/` payload does not run agents. It distributes instructions that
agents read. The Agents platform outside the payload runs agents.

## No CLI in the payload

The payload ships no `agents` binary. Sync is a procedure executed by an agent.
A CLI is deferred, not rejected. The platform can have its own CLI outside the
payload.

## No versions or release tags for the payload

Consumers pin a commit. There is no semantic versioning, no release process, and
no immutable-tag policy to maintain. The platform can release independently.

## No harness-specific files in the payload

No `CLAUDE.md`, no `.cursor/rules/`, no `copilot-instructions.md`. A user whose
harness does not read `AGENTS.md` may add a pointer manually.

Tool neutrality is binding. The payload does not add harness-specific fields,
adapters, or generated files. A consumer may add its own outside the managed
paths. This applies to `optional/` as well.

## No platform or stack assets in the core payload

Jira, GitLab, and framework-specific workflows do not enter `agents/`. They may
ship under `optional/` as opt-in bundles. A bundle keeps the generic payload
portable. The consumer copies a bundle only when it uses that platform or stack.

A generic database design workflow may ship under `optional/`. Framework
scaffolding and project-specific runtime checks stay consumer-owned.

An optional bundle may name a platform or a stack. It must not name a consumer's
repository, host, organization, product, or project key.

## Not a package manager

No dependency resolution, no transitive assets, and no lockfile beyond
`.agents/config.yaml`.

## No agent runtime in CI

Sync ships one static workflow template (ADR 0024). It runs only the
validator, Markdown lint, and format checks, after the consumer reviews and
merges it. Sync never executes it. Running an agent in CI needs a runner and
credentials, which is out of scope for the payload until a payload CLI exists.

## No automatic execution of synced content

Sync never runs fetched content.
