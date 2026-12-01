# AI agent integration

Use the repository as a reviewed skill bundle, keeping SKILL.md and its relative references together. For ChatGPT Skills, import the bundle through the supported skill-management interface if available. For Hermes, Claude Code, OpenCode and Antigravity, consult the installed agent's current skill import mechanism; do not assume that all clients share an identical format or installation path. Verify discovery and read-only behavior before granting shell or OCI access.

## Suggested agent instruction

> Read SKILL.md and the relevant references. Start with a read-only tenancy audit. Report account plan, home region, all compartments, availability domains, usage, backups, billing, existing workloads and proposed resources. Do not create resources, modify IAM, enable a timer in live mode, or change existing services without explicit approval. Keep secrets local and redact reports. Use dry-run and mock tests before requesting launch approval.

## Hermes-specific guidance

- Hermes loads a skill as a single `SKILL.md` plus bundled `references/`, `scripts/`, `assets/` and `agents/` sub-directories under one skill folder. This repository's layout maps 1:1 to that model.
- **YAML frontmatter**: Hermes' native skill loader expects SKILL.md to start with a YAML block (`name`, `description`, and optional metadata). This repository's SKILL.md is plain markdown (no frontmatter). Importing into Hermes without adding frontmatter relies on the importer accepting markdown-only skills; add a minimal frontmatter variant if the loader requires it. Do not commit a second copy of SKILL.md; keep one source of truth.
- **Discovery**: after import, confirm the skill appears in the Hermes skill index with the correct trigger description; test that `skill_view` returns the full text including the safeguard list.
- **Execution**: Hermes agents run scripts from their own terminal; the launcher's `fcntl` lock and POSIX marker semantics mean the watcher is expected to run on the Linux host (E2/A1), not on the agent's local machine.
- **Secrets**: the Hermes agent host is a separate trust domain; never store the Telegram env file or `a1-config.json` on the agent host — keep them on the watcher.
- **Verification status**: Hermes import is *structurally compatible* (layout matches), **not yet verified** by an actual import-and-discover round trip.

## Claude Code / OpenCode / Antigravity

- Claude Code: reads `CLAUDE.md` (or `AGENTS.md`, which it honours) at repo root; both are present or can be added without touching the skill bundle.
- OpenCode / Antigravity: no repo-specific manifest currently; import behavior must be demonstrated on the target client before claiming support.

## Acceptance checklist

- Agent can read bundled references and scripts.
- No credential values are copied into chat, logs or Git.
- Dry-run is the default; live operations require approval.
- Existing production workloads are untouched.
- Current Oracle limits are verified independently.

## Compatibility classification

| Agent | Status | Evidence |
| --- | --- | --- |
| ChatGPT Skills | Verified (declared) | `agents/openai.yaml` OpenAI manifest; icon paths resolve |
| Hermes | Structural (unverified import) | Layout matches Hermes skill model; no YAML frontmatter; import not yet round-tripped |
| Claude Code | Structural | `AGENTS.md` (added Phase 2C) is honoured by Claude Code conventions; no repo-specific test |
| OpenCode | Unverified | No repo marker; import path untested |
| Antigravity | Unverified | No repo marker; import path untested |

Compatibility is guidance only; each agent's actual import and execution behavior must be tested separately.
