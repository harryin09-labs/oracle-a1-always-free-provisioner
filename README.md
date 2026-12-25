<div align="center">

# Oracle A1 Always Free Provisioner

**Cloud infrastructure · Approval-gated provisioning**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/harryin09-labs/oracle-a1-always-free-provisioner/actions/workflows/ci.yml/badge.svg)](https://github.com/harryin09-labs/oracle-a1-always-free-provisioner/actions/workflows/ci.yml)
[![Harpreet Singh Lab](https://img.shields.io/badge/Harpreet%20Singh%20Lab-0D1117?style=flat-square&logo=github&logoColor=white)](https://github.com/harryin09-labs) ![Focus](https://img.shields.io/badge/Focus-OCI-0969DA?style=flat-square)

</div>

---

Automated, approval-gated Oracle Cloud Infrastructure (OCI) Ampere A1 Flex capacity acquisition.

**Target:** 2 OCPUs · 12 GB RAM · 100 GB boot volume (A1 Flex, `VM.Standard.A1.Flex`).

The project helps operators retry capacity shortages only after backend work-request reconciliation, using a lightweight Linux watcher and an hourly systemd timer. Availability and zero billing are not guaranteed.

## Features

- Dry-run by default; explicit `--launch` approval required for real launch requests.
- Instance-principal authentication on an OCI watcher (no long-lived keys on host).
- Duplicate, pending-request and terminating-instance guards.
- Capacity errors retain pending markers; terminal work-request failure and unchanged inventory are required before a later retry.
- Optional Telegram notifications on state transitions.
- SSH hardening guidance for newly provisioned instances only.
- Mock-based Python unit tests (no `oci` dependency, no live cloud calls).

## Architecture

```mermaid
flowchart TD
 A[Operator or AI agent] --> B[Read-only tenancy audit]
 B --> C[Dry-run watcher]
 C --> D{Explicit launch approval?}
 D -->|No| C
 D -->|Yes| E[OCI launch request]
 E -->|Capacity shortage| G[Hold and reconcile]
 G -->|Correlated FAILED request and unchanged inventory| F[Eligible for next approved timer run]
 F --> D
 E -->|Ambiguous response| G
 G -->|Unresolved or unmatched| J[Stop and inspect OCI]
 E -->|Accepted| H[Check instance state]
 H -->|RUNNING| I[Verify SSH and notify]
```

## Installation

There is no binary to install. The skill bundle is a directory; drop it where your agent (or shell) expects it.

**Hermes Agent (native skill):**

```bash
# 1. Clone (or copy) the bundle into a skill directory.
git clone https://github.com/harryin09-labs/oracle-a1-always-free-provisioner \
  ~/.hermes/skills/oracle-a1-always-free-provisioner

# 2. Confirm discovery (read-only; no OCI access):
hermes skills list --source local | grep oracle-a1
hermes skills inspect oracle-a1-always-free-provisioner
```

**ChatGPT / Codex (agent skills bundle):** the root `SKILL.md` + `agents/openai.yaml` is a standard Agent Skills bundle; upload the directory (or ZIP) via the ChatGPT Skills / Codex `skills` interface.

**Standalone on a Linux watcher host:**

```bash
git clone https://github.com/harryin09-labs/oracle-a1-always-free-provisioner ~/a1-watcher
python3 -m venv ~/a1-watcher-env
~/a1-watcher-env/bin/pip install oci
# Place launcher + config + SSH public key under /home/ubuntu (see SKILL.md step 5).
~/a1-watcher-env/bin/python ~/a1-watcher/scripts/a1_launcher.py \
  --config ~/a1-config.json            # dry-run by default
sudo bash ~/a1-watcher/scripts/install_timer.sh \
  /home/ubuntu/a1_launcher.py /home/ubuntu/a1-config.json
```

## Supported architecture

| Component | Requirement |
| --- | --- |
| **Target OCI shape** | `VM.Standard.A1.Flex` (ARM64 / aarch64) — 2 OCPU, 12 GB, 100 GB boot |
| **OCI image** | Currently-available ARM64 Ubuntu 24.04 non-minimal (verify current availability) |
| **Watcher host** | Any Linux host with systemd, Python 3.11–3.13 and the `oci` SDK (existing E2 Micro or new A1) |
| **Test runner** | CPython 3.11, 3.12, 3.13 (CI matrix, hosted x86_64 runners) |
| **Mock test suite** | Platform-agnostic (OCI SDK fully mocked; runs on Linux, macOS, Windows) |
| **Shell scripts** | bash 4+, `systemctl`, `sshd` — POSIX only |

The **launcher logic itself is platform-agnostic Python**; the **watcher deployment target** is aarch64 Linux.

## Safety warnings

- **Dry-run is the default.** A real launch requires the explicit `--launch` flag *and* a recorded tenancy-wide audit (all compartments, volumes, backups, billing, home-region Free Tier eligibility).
- **Never clear a pending marker** (`~/.oracle-a1-provisioner/pending.json`) merely because the API returned a capacity error or no VM is visible. Check [the reconciliation procedure](references/troubleshooting.md). Missing, active, conflicting or uncorrelated work requests fail closed. Do not run another provisioning client concurrently.
- **Protect existing infrastructure** — never restart or modify a running E2 watcher, n8n, PostgreSQL, OmniRouter or Caddy deployment while auditing.
- **Never commit tokens, private keys, live OCIDs or personal network information.** Telegram credentials live in a mode-600 env file, kept off the watcher host.
- **OCI Free Tier terms, quotas, shape availability and pricing change** — re-verify against [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) before each deployment.
- **This is an independent community project, not an official Oracle product.**

## AI agent usage example

```text
# Hermes (once the skill is installed):
skill_view(name='oracle-a1-always-free-provisioner')
# Hermes agent then follows SKILL.md: read-only audit → dry-run → launch approval.

# Suggested agent instruction (see docs/AGENT-INTEGRATION.md):
> Read SKILL.md and the relevant references. Start with a read-only tenancy
> audit. Report account plan, home region, all compartments, availability
> domains, usage, backups, billing, existing workloads and proposed resources.
> Do not create resources, modify IAM, enable a timer in live mode, or change
> existing services without explicit approval. Keep secrets local and redact
> reports. Use dry-run and mock tests before requesting launch approval.
```

The Hermes platform gate (`platforms: [linux]` in `SKILL.md`) means the skill auto-appears on the Linux watcher host and is explicitly-loadable (but gated) on non-Linux agent hosts.

## Local testing (Linux / any platform)

```bash
python3 -m venv .venv
. .venv/bin/activate          # or use a plain Python 3.11+ install
# No `pip install oci` needed — the suite mocks the SDK:
python -m unittest discover -s tests -v
```

Shell:

```bash
bash -n scripts/install_timer.sh scripts/harden_ssh.sh
shellcheck scripts/install_timer.sh scripts/harden_ssh.sh
```

Tests use mocked OCI interfaces; they do **not** establish live OCI compatibility, account eligibility or available capacity.

## Repository layout

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Agent workflow, safeguards and YAML frontmatter (OpenAI + Hermes compatible) |
| `agents/openai.yaml` | OpenAI / ChatGPT / Codex / Atlas skill manifest |
| `assets/config.example.json` | Launcher config template (`REPLACE_*` placeholders) |
| `assets/icon.svg` | Skill icon |
| `scripts/` | `a1_launcher.py`, `install_timer.sh`, `harden_ssh.sh` |
| `references/` | Deployment (`existing-e2.md` / `fresh-account.md`) and `troubleshooting.md` |
| `tests/` | Mock-based unit tests (no live OCI, no `oci` package) |
| `results/` | Sanitized verification evidence (keep unsanitized identifiers out of public copies) |
| `docs/AGENT-INTEGRATION.md` | Per-agent compatibility notes and acceptance checklist |
| `AGENTS.md` | Cross-agent development conventions and safety boundaries |
| `CONTRIBUTING.md` | Contribution instructions |

## Tested behavior vs live OCI availability

| Verified (evidence in this repo) | Not yet verified (live / environment-dependent) |
| --- | --- |
| Mock unit suite (32 tests, POSIX permission check skipped on non-POSIX) | Live SDK integration, including WorkRequestClient visibility and IAM |
| `bash -n` + ShellCheck v0.10.0 on the two shell scripts | OCI account eligibility, Free Tier home-region availability, current shape/region stock |
| SKILL.md YAML frontmatter (OpenAI Agent Skills + Hermes loader) | Actual A1 host capacity in the user's tenancy at deploy time |
| Hermes native discovery + frontmatter parse (read-only) | Live Telegram notification delivery end-to-end |
| Existing mock-only GitHub Actions CI configuration (x86_64, CPython 3.11–3.13) | Behavior on the user's specific tenancy, compartments and quotas |
| No live OCI requests from the test suite (no `oci` import, no secrets) | Zero-billing guarantee (depends on account plan + usage) |

The v1.0.0 tag is preserved. The work-request safety hardening is proposed for review; live OCI provisioning and reconciliation have not been certified.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution workflow, safety invariants, and testing requirements.

## Troubleshooting

See [references/troubleshooting.md](references/troubleshooting.md) for recovery guidance.

## License

Licensed under the [MIT License](LICENSE).