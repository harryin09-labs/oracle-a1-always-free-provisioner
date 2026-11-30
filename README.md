<div align="center">

# Oracle A1 Always Free Provisioner

**Cloud infrastructure · Approval-gated provisioning**

[![Harpreet Singh Lab](https://img.shields.io/badge/Harpreet%20Singh%20Lab-0D1117?style=flat-square&logo=github&logoColor=white)](https://github.com/harryin09-labs) ![Focus](https://img.shields.io/badge/Focus-OCI-0969DA?style=flat-square)

</div>

---

Automated, approval-gated Oracle Cloud Infrastructure (OCI) Ampere A1 Flex capacity acquisition.

**Target:** 2 OCPUs · 12 GB RAM · 100 GB boot volume.

The project helps operators retry confirmed capacity shortages using a lightweight Linux watcher and an hourly systemd timer. Availability and zero billing are not guaranteed.

## Features

- Dry-run by default; explicit authorization for real launch requests.
- Instance-principal authentication on an OCI watcher.
- Duplicate and pending-request guards, capacity retry handling and optional Telegram notifications.
- SSH hardening guidance for newly provisioned instances only.
- Mock-based Python unit tests.

## Architecture

```mermaid
flowchart TD
 A[Operator or AI agent] --> B[Read-only tenancy audit]
 B --> C[Dry-run watcher]
 C --> D{Explicit launch approval?}
 D -->|No| C
 D -->|Yes| E[OCI launch request]
 E -->|Confirmed capacity shortage| F[Hourly retry]
 F --> E
 E -->|Ambiguous response| G[Hold and reconcile]
 E -->|Accepted| H[Check instance state]
 H -->|RUNNING| I[Verify SSH and notify]
```

## Getting started

1. Read [SKILL.md](SKILL.md) and verify current [Oracle Free Tier terms](https://www.oracle.com/cloud/free/).
2. Choose the [existing E2 watcher guide](references/existing-e2.md) or [fresh account guide](references/fresh-account.md).
3. Audit all compartments, availability domains, compute, storage, backups, billing and home-region eligibility. The runtime checks are not a complete tenancy audit.
4. Prepare narrowly scoped instance-principal access, a compatible ARM64 image, networking and an SSH public key.
5. Configure the watcher using [the example configuration](assets/config.example.json). Keep actual configuration and credentials outside Git.
6. Install the OCI SDK in an isolated Python virtual environment and validate the launcher in dry-run mode. Follow the deployment guide for exact placement and timer setup.
7. Only after explicit approval and independent cost checks, enable real launch mode according to SKILL.md. Never clear pending markers without reconciliation.

## Local testing (Linux)

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install oci
python -m unittest discover -s tests -v
```

Tests use mocked OCI interfaces; they do not establish live OCI compatibility, account eligibility or available capacity.

## Repository layout

| Path | Purpose |
| --- | --- |
| SKILL.md | Agent workflow and mandatory safeguards |
| agents/ | Agent metadata |
| assets/ | Example configuration and icon |
| scripts/ | Launcher, timer installation and SSH hardening |
| references/ | Deployment and troubleshooting guides |
| tests/ | Unit tests |

## Safety and limitations

Never commit tokens, private keys, live OCIDs or personal network information. Keep Telegram credentials in a restricted environment file. Do not modify existing production services. Capacity shortages cannot be bypassed. OCI pricing and eligibility must be checked before each deployment. This is an independent community project, not an official Oracle product.

See [troubleshooting](references/troubleshooting.md) for recovery guidance. A stable release and license remain subject to review.
