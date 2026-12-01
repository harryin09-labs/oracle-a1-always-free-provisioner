# Phase 2E Release Readiness Report

Date: 2026-12-01 (IST)

## 1. Main branch investigation

- **Origin/main commit**: `f484cc2` — "docs: unify developer portfolio branding while preserving project documentation" by `harryin09-labs <harryin09@gmail.com>`, 2026-11-30 21:02 IST.
- **Changed files**: `README.md` only (10 lines added: center-aligned title, lab badge, focus badge, horizontal rule).
- **Provisioning logic**: No changes to `scripts/a1_launcher.py`, `install_timer.sh`, or `harden_ssh.sh` (blob SHAs unchanged from previous main `ff05f4a`).
- **Merge conflicts**: One conflict in `README.md` (our CI badge + restructured header vs. their branding badges). Resolved by combining both sets of badges under a unified center-aligned header.
- **No unexpected modifications**: All changes are documentation-only. No production code, secrets, or infrastructure identifiers introduced.

## 2. Merge conflict resolution

- Merged `origin/main` into `phase2c-security-ci` with a normal merge commit (`73786d2`).
- Conflict resolution in `README.md`: preserved Phase 2D CI badge, added maintainer's branding badges and horizontal rule, retained all Phase 2D content.
- No force push; pushed normally to `origin/phase2c-security-ci`.
- PR #1 remains open, mergeable state DIRTY (review branch diverged from main — expected; no merge into main performed).

## 3. Obsolete branch cleanup

- **Branch deleted**: `phase2c-ci-verification` (remote only) via `git push origin --delete phase2c-ci-verification`.
- **Verification**: Remote branch absent from `git ls-remote --heads origin`. Local tracking branch remains (not fully merged, expected).
- **Evidence preserved**: Raw A1 public IP + host alias from the obsolete branch were already documented in `results/phase2d-exposure-reconciliation.md` and the RAW files are stored privately in `G:\AI\oracle-a1-evidence-private\`.
- **Limitation**: Historical commits `1506c45`/`3d85926` remain fetchable by full SHA until GitHub garbage collection (no erasure claim). GitHub Support intervention not requested (LOW sensitivity, branch deletion + supersession is proportionate).

## 4. Remaining public exposure limitations

- Obsolete branch commits are unreachable from any branch head but may persist in GitHub's object store and edge caches until GC.
- No forks of this private repo exist (sole remote).
- All current branch heads and PR #1 carry sanitized evidence only.

## 5. Latest PR head & CI run

| Field | Value |
|-------|-------|
| PR #1 head SHA | `73786d29a0b47d29b6eff54d27aaf34e9d28810` |
| PR #1 state | OPEN, mergeable: false (DIRTY — review branch has merge commit ahead of main) |
| Latest CI run | Run 46573006510 (workflow: CI, event: pull_request) |
| CI run URL | https://github.com/harryin09-labs/oracle-a1-always-free-provisioner/actions/runs/46573006510 |
| CI head SHA | `73786d2` |
| CI conclusion | **success** (all 4 jobs green) |

## 6. Test and ShellCheck results

| Job | Runner | Python | Tests | Result |
|-----|--------|--------|-------|--------|
| unit-tests | ubuntu-latest (x86_64) | 3.11 | 18 run, 0 failures, 1 skipped (POSIX marker perms) | **PASS** |
| unit-tests | ubuntu-latest (x86_64) | 3.12 | 18 run, 0 failures, 1 skipped | **PASS** |
| unit-tests | ubuntu-latest (x86_64) | 3.13 | 18 run, 0 failures, 1 skipped | **PASS** |
| shell-checks | ubuntu-latest (x86_64) | — | bash -n + ShellCheck v0.10.0 (pinned) | **PASS** |

- No live OCI calls (test suite mocks `oci` SDK; no `oci` package installed; CI has no secrets).
- ShellCheck download URL + SHA-256 verified: `https://github.com/koalaman/shellcheck/releases/download/v0.10.0/shellcheck-v0.10.0.linux.x86_64.tar.xz` → `6c881ab0698e4e6ea235245f22832860544f17ba386442fe7e9d629f8cbedf87`.

## 7. Provisioning script integrity

| Script | Blob SHA (main @ f484cc2) | Blob SHA (phase2c-security-ci @ 73786d2) | Status |
|--------|---------------------------|------------------------------------------|--------|
| `scripts/a1_launcher.py` | `4e19cd3f03ebcb5f8ca9201e9d1850eba3fb3439` | `4e19cd3f03ebcb5f8ca9201e9d1850eba3fb3439` | **IDENTICAL** |
| `scripts/install_timer.sh` | `f565d992f8efbab91db9044101457608878efd0e` | `f565d992f8efbab91db9044101457608878efd0e` | **IDENTICAL** |
| `scripts/harden_ssh.sh` | `4779b9e5dd56b210cd2c56b1e707b705e67bda63` | `4779b9e5dd56b210cd2c56b1e707b705e67bda63` | **IDENTICAL** |

No provisioning logic changes. Byte-identity confirmed across main and review branch.

## 8. Hermes compatibility results

| Check | Method | Result |
|-------|--------|--------|
| Discovery | `iter_skill_index_files` (Hermes loader) | **DISCOVERED** as `oracle-a1-always-free-provisioner` |
| Frontmatter parse | `parse_frontmatter` (Hermes parser) | **PARSED** — all fields valid |
| Platform gating | `skill_matches_platform(frontmatter)` | **GATED** — `platforms: [linux]` correctly excludes Windows host auto-load |
| Reference integrity | 6 relative paths (`references/`, `scripts/`, `assets/`) | **ALL RESOLVE** |
| Safety markers | 5 safeguard strings present in loaded body | **ALL PRESENT** |
| OpenAI manifest | YAML parse of `agents/openai.yaml` | **VALID** — products: chatgpt, codex, api, atlas |

**Hermes linter (advisory only, 0 errors, 4 warnings):**
- `description-length` (200 chars > 60-char index truncation) — advisory.
- `forbidden-file` (README.md, CHANGELOG.md, .gitignore in skill root) — advisory (scaffolding files not typical for skills).

**Classification**: Native discovery & frontmatter parse = **VERIFIED**; live skill_view round-trip & live execution path = **UNTESTED** (no actual import/execution performed).

## 9. Release package manifest & checksum

- **Package**: `oracle-a1-always-free-provisioner-0.9.0-skill.zip` (22 members, 41,199 bytes)
- **Source commit**: `73786d29a0b47d29b6eff54d27aaf34e9d28810`
- **ZIP SHA-256**: `14b1be008ec99a3286c6ce09c8a69b1235ca1e5666b32fae9b59caef7d1a07c7`
- **Manifest**: `MANIFEST.json` (per-file SHA-256 for all 22 members)
- **Contents**: SKILL.md, agents/, assets/, references/, scripts/, tests/, README.md, AGENTS.md, CONTRIBUTING.md, SECURITY.md, CHANGELOG.md, docs/, results/ (sanitized)
- **Excluded**: .git/, __pycache__/, .venv/, .pytest_cache/, .env*, *.pem|key|ppk, raw evidence, private configs
- **Sanitized scan**: Clean — no 130.210.x IPs, host aliases, private keys, tokens, or personal identifiers.

## 10. License approval status

- **Proposed**: MIT License (full text in `LICENSE-MIT-PROPOSED.txt`, 1104 bytes).
- **Status**: Pending separate maintainer approval. Not activated. No license badge in README. No LICENSE file at repo root.

## 11. Remaining limitations

1. **Mock-only evidence** — all test evidence is mock-based; live `oci` SDK signatures and tenancy-specific behavior must be re-verified at each deployment.
2. **No zero-billing guarantee** — A1 service quotas can exceed Always Free allocation; account plan + usage audit required per deployment.
3. **Single-watcher scope** — launcher is conservative and single-compartment-scoped at runtime; tenancy-wide audit is a manual step.
4. **Platform asymmetry** — watcher deployment target is aarch64 Linux (`platforms: [linux]`); mock suite runs cross-platform; Windows dev machines skip POSIX marker test (expected).
5. **ShellCheck v0.10.0 pin** — future major ShellCheck bump may surface new findings; CI will block until resolved.
6. **Obsolete branch residue** — historical commits with raw IP/alias remain fetchable by SHA until GC (see §3).
7. **No live Hermes import/execution test** — only read-only discovery + parse verified.

## 12. Final verdict

**CONDITIONAL PASS** — all verification gates satisfied for the pre-release candidate.

| Gate | Status |
|------|--------|
| Provisioning logic unchanged | PASS |
| Mock test suite (3.11/3.12/3.13) | PASS |
| ShellCheck blocking (pinned v0.10.0) | PASS |
| GitHub Actions pinned to commit SHAs | PASS |
| SKILL.md frontmatter (OpenAI + Hermes) | PASS |
| Hermes native discovery/parse/gating | PASS |
| README/CONTRIBUTING/CHANGELOG updated | PASS |
| Obsolete branch deleted (remote) | PASS |
| Release package clean + checksummed | PASS |
| License approved | **PENDING** (separate gate) |
| Release published/tagged | **NOT YET** (separate gate) |

The skill bundle is ready for v1.0.0 release **conditional on MIT license approval and explicit maintainer sign-off**. No further technical work is required.

---

*Report committed to `results/phase2e-release-readiness.md` on `phase2c-security-ci` @ `73786d2`.*