# Contributing to Oracle A1 Always Free Provisioner

Thank you for contributing. This is a small, safety-critical skill bundle, so
changes are expected to be conservative and well-tested. The goal is to keep
the provisioning logic auditable and the skill portable across agent clients.

## Before you start

- Read [SKILL.md](SKILL.md) (the canonical agent workflow and safeguards).
- Read [AGENTS.md](AGENTS.md) (cross-agent development conventions and safety
  boundaries) and [SECURITY.md](SECURITY.md) (reporting + deployment
  boundaries).
- Skim [docs/AGENT-INTEGRATION.md](docs/AGENT-INTEGRATION.md) if your change
  touches agent metadata or compatibility.

## Contribution workflow

1. **Fork & branch.** Fork the repo and create a branch from `main`:
   `feat/…`, `fix/…` or `docs/…`.
2. **Make a focused change.** One concern per PR. Prefer small, reviewable diffs.
3. **Run the full local verification** (below) and paste the result into your
   PR description.
4. **Open a pull request** against `main`. Do not merge yourself; a maintainer
   merges after CI is green and the checklist is satisfied.

## Safety invariants (do not break these)

- **No live OCI by default.** The watcher is dry-run unless `--launch` is
  explicitly passed. Mock tests must never import the live `oci` SDK or make
  network calls.
- **Read-only by default.** Audits, dry-runs and mock tests need no approval;
  Create/Modify IAM/Instance/VNIC/Subnet actions need explicit user approval.
- **Never modify `scripts/a1_launcher.py`** without first extending
  `tests/test_launcher.py` (mocks only) and running the suite.
- **Keep the distributable skill secret-free.** No live OCIDs, bot tokens,
  private keys or personal chat addresses — use the `REPLACE_*` placeholder
  convention from `assets/config.example.json`.
- **Provisioning logic changes** must stay byte-identical across the review
  branch unless the change is explicitly part of the PR's purpose (verify with
  a blob/hash comparison in your PR notes).

## Testing requirements

```bash
# Mock unit suite (no `oci` package needed; works on any platform):
python -m unittest discover -s tests -v

# Shell:
bash -n scripts/install_timer.sh scripts/harden_ssh.sh
shellcheck scripts/install_timer.sh scripts/harden_ssh.sh   # v0.10.0
```

- On Linux/macOS the POSIX marker-permission test runs; on Windows it is
  skipped (that is expected and not a failure).
- CI (GitHub Actions, `.github/workflows/ci.yml`) runs the suite on
  CPython 3.11/3.12/3.13 on hosted x86_64 runners and gates on `bash -n`
  + ShellCheck (blocking).
- Keep tests hermetic: no network, no filesystem outside a temp dir, no secrets.

## Linting & style

- Python: 3.11+ stdlib; the launcher depends on `oci` only at live runtime.
  No test-time dependencies.
- Shell: bash 4+, `set -euo pipefail` style; clean under ShellCheck v0.10.0
  with no `--severity` relaxation.
- JSON config: validate against the mandatory-field list in `read_config()`
  (region, compartment_id, availability_domain, image_id, subnet_id,
  ssh_public_key_file, instance_name + fail-closed shape/ocpus/memory/boot/
  storage checks).
- Markdown: keep `SKILL.md` under ~500 lines; move reference material into
  `references/`. Preserve YAML frontmatter validity (see below).

## SKILL.md metadata

`SKILL.md` must remain valid for both the [OpenAI Agent Skills
spec](https://agentskills.io/specification) and the Hermes native skill
loader:

- Frontmatter is a YAML block with at least `name` and `description`.
- `name` is lowercase-hyphen, ≤64 chars, matches the skill directory name.
- `description` is a single clear sentence (≤~1024 chars; the index truncates
  long text).
- Optional but encouraged: `version`, `author`, `license`, `platforms`,
  `compatibility`, and `metadata.hermes.tags` / `metadata.hermes.related_skills`.
- Validate after editing:
  `python -m tools.skill_linter SKILL.md` (Hermes) and re-run
  `python -c "import yaml,sys; yaml.safe_load(open('SKILL.md').read().split('---')[1])"`
  to confirm the YAML block parses.

## PR checklist

- [ ] Full mock suite passes (`python -m unittest discover -s tests -v`).
- [ ] Shell scripts pass `bash -n` and ShellCheck v0.10.0 (no new findings).
- [ ] No new live OCIDs, tokens, private keys or personal identifiers.
- [ ] If `SKILL.md` changed: frontmatter still parses; instructions preserved.
- [ ] If `scripts/a1_launcher.py` changed: `tests/test_launcher.py` extended first.
- [ ] CI badge green on the PR head.
- [ ] No merge, no release, no license activation, no live OCI request from the PR itself.

## Versioning & release notes

- Bump the `version` in `SKILL.md` frontmatter for meaningful skill changes.
- Record user-facing changes in `CHANGELOG.md` under the current heading.
- Do **not** tag or publish a release in a contribution PR — that is a
  separate, explicitly-approved step.

## Questions

Open an issue or start a discussion. For agent-client-specific behavior,
reference the relevant section of [docs/AGENT-INTEGRATION.md](docs/AGENT-INTEGRATION.md).
