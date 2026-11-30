# AGENTS.md

Guidance for AI coding agents (Claude Code, OpenCode, Antigravity, Hermes, ChatGPT/Codex) working in this repository. The canonical agent workflow is `SKILL.md`; this file adds cross-agent development conventions and safety boundaries.

## Repository structure

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Agent workflow and non-negotiable safeguards (read this first) |
| `agents/openai.yaml` | OpenAI skill manifest (ChatGPT/Codex/Atlas) |
| `assets/config.example.json` | Launcher config template — all values are `REPLACE_*` placeholders |
| `scripts/a1_launcher.py` | Idempotent capacity launcher (dry-run by default; `--launch` submits) |
| `scripts/install_timer.sh` | Installs the hourly dry-run systemd timer (dry-run by default) |
| `scripts/harden_ssh.sh` | SSH hardening for the NEW A1 only (refuses without authorized_keys) |
| `references/` | Deployment (existing-e2 / fresh-account) and troubleshooting guides |
| `tests/` | Mock-based unit tests (no live OCI calls, no `oci` package required) |
| `results/` | Verification evidence (keep unsanitized infrastructure identifiers out of public copies) |

## Development instructions

- Python 3.11+ (launcher uses only stdlib + `oci` when live). Run the suite with
  `python -m unittest discover -s tests -v`. No test dependencies; the OCI SDK is mocked.
- Shell: bash 4+, `set -euo pipefail` style; syntax-check with `bash -n`, lint with `shellcheck`.
- JSON config: validate against the mandatory-field list in `read_config()` (region,
  compartment_id, availability_domain, image_id, subnet_id, ssh_public_key_file,
  instance_name + fail-closed shape/ocpus/memory/boot/storage checks).
- Keep the distributable skill free of live OCIDs, bot tokens, private keys and
  user chat addresses; use the `REPLACE_*` placeholder convention.
- On any change to `scripts/a1_launcher.py`, extend `tests/test_launcher.py` first
  (mocks only) and run the suite.

## Mandatory safety boundaries (read-only default)

1. **Read-only by default**: audits, dry-runs and mock tests need no approval.
   Any Create/Modify IAM/Instance/VNIC/Subnet action needs explicit user approval.
2. **Dry-run is the launcher default.** A real launch requires the explicit
   `--launch` flag AND a recorded tenancy-wide audit (all compartments, volumes,
   backups, billing, home-region Free Tier eligibility).
3. **Never clear a pending marker** (`~/.oracle-a1-provisioner/pending.json`)
   without inspecting the OCI console/work requests; ambiguous responses fail closed.
4. **Protect existing infrastructure**: never restart or modify a running
   E2 watcher, n8n, PostgreSQL, OmniRouter or Caddy deployment while auditing.
5. **Prefer short-lived work**: systemd oneshot timers with `Nice=10`; do not
   add continuously-running monitoring containers to a 1 GB E2.

## Approval requirements for real provisioning

- Tenancy-wide cost/eligibility audit recorded and referenced.
- Instance principal + dynamic-group IAM verified with read-only `get_instance`
  on the watcher (auth ≠ authorization).
- Timer switched to `--launch` for ONE controlled run; markers inspected before
  re-enabling the timer.
- A1 must reach `RUNNING` in OCI and the user must validate SSH before
  "deployed" may be claimed.

## Secret handling

- SSH: public keys only in repo/hosts; new keys generated locally and backed up.
- Telegram bot token: a mode-600 env file (`a1-telegram.env`), never JSON, never
  shell history, never logs (the launcher logs exception types only).
- Never print, paste or commit: tokens, private keys, live OCIDs, IPs, chat IDs.
  Rotate on any leak.

## Compatibility notes (verified vs structural vs unverified)

- **Verified**: ChatGPT Skills — `agents/openai.yaml` manifest with interface +
  policy blocks; icon paths resolve to `assets/icon.svg`.
- **Structural**: Hermes — the SKILL.md + references/ + scripts/ layout is
  importable as a Hermes skill; SKILL.md currently has NO YAML frontmatter,
  which Hermes native skill loading expects (see docs/AGENT-INTEGRATION.md).
- **Unverified**: Claude Code, OpenCode, Antigravity — no repo-specific manifest
  or test exists yet; import behavior must be demonstrated before claiming support.
