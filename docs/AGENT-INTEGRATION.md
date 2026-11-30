# AI agent integration

Use the repository as a reviewed skill bundle, keeping SKILL.md and its relative references together. For ChatGPT Skills, import the bundle through the supported skill-management interface if available. For Hermes, Claude Code, OpenCode and Antigravity, consult the installed agent's current skill import mechanism; do not assume that all clients share an identical format or installation path. Verify discovery and read-only behavior before granting shell or OCI access.

## Suggested agent instruction

> Read SKILL.md and the relevant references. Start with a read-only tenancy audit. Report account plan, home region, all compartments, availability domains, usage, backups, billing, existing workloads and proposed resources. Do not create resources, modify IAM, enable a timer in live mode, or change existing services without explicit approval. Keep secrets local and redact reports. Use dry-run and mock tests before requesting launch approval.

## Acceptance checklist

- Agent can read bundled references and scripts.
- No credential values are copied into chat, logs or Git.
- Dry-run is the default; live operations require approval.
- Existing production workloads are untouched.
- Current Oracle limits are verified independently.

Compatibility is guidance only; each agent's actual import and execution behavior must be tested separately.
