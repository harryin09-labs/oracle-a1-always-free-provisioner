# Changelog

## Unreleased (v1.0.0 candidate — pending license + release approval)

- **SKILL.md metadata** — added YAML frontmatter (OpenAI Agent Skills spec +
  Hermes native loader compatible): `name`, `description`, `version`, `author`,
  `license`, `platforms: [linux]`, `compatibility`, `metadata.hermes.*`. All
  original skill instructions and safety restrictions preserved verbatim.
- **Hermes compatibility verified (read-only)** — native discovery, frontmatter
  parse, platform gating, relative reference integrity and safety-boundary
  markers all confirmed against the installed Hermes v0.20.4 loader code.
- **CI finalization** — ShellCheck converted from report-only to a **blocking**
  check (pinned static v0.10.0 binary, SHA-256 verified); GitHub Actions pinned
  to immutable commit SHAs (checkout v6.0.3 → `df4cb1c0…`, setup-python v6.3.0 →
  `ece7cb06…`); Python 3.11–3.13 matrix and read-only `contents: read`
  permission preserved.
- **Professional presentation** — README.md expanded (CI badge, installation,
  supported architecture, safety warnings, AI-agent usage example, contribution
  pointer, tested-vs-live distinction); new CONTRIBUTING.md.
- **Phase 2D exposure reconciliation** — obsolete `phase2c-ci-verification`
  branch audited; raw A1 public IP + host alias identified on two files of that
  branch; RAW evidence preserved outside the repository
  (`oracle-a1-evidence-private/`); deletion command prepared (separate approval
  pending). See `results/phase2d-exposure-reconciliation.md`.
- **Phase 2C (already reviewed)** — GHA workflow with least-privilege
  permissions, mock test-suite expansion (18 tests), AGENTS.md,
  agent-integration guidance, sanitized Phase 2B evidence.
- Add project overview, architecture diagram and safe deployment workflow.
- Add security policy and local file exclusion rules.
- Add AI agent integration guidance.

## Initial publication

- Publish original Oracle A1 provisioner skill and supporting scripts,
  references and tests.

A stable version will be tagged only after security review, test verification
and maintainer approval. Proposed license: MIT (pending separate approval —
see release documentation).
