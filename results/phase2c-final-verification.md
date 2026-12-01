# Phase 2C — Final Verification Report

Date: 2026-11-30 (IST)
Repo: G:\AI\oracle-a1-always-free-provisioner · https://github.com/harryin09-labs/oracle-a1-always-free-provisioner
Review branch: `phase2c-security-ci` @ 0ed9b26 → **Pull Request #1** (open, not merged)

---

## 1. Repository reconciliation (Task 1)

- Remote identity confirmed: `https://github.com/harryin09-labs/oracle-a1-always-free-provisioner`
- Pre-gate refs: main @ ff05f4a, phase2-professional-enhancement @ ff05f4a,
  phase2c-ci-verification @ 1506c45 (prior gate's submitted report branch).
- **Phase 2 merge into main**: ff05f4a is the tip of the Phase 2 branch; remote
  main was fast-forwarded 5fc9d53→ff05f4a during the prior "Authorization" gate
  (`git push origin main`, `5fc9d53..ff05f4a`). No force, no squash — a
  fast-forward push from this working copy (commit evidence: remote main ==
  branch tip, both ff05f4a).
- Unpublished evidence commit: 3d85926 (local main, "record Phase 2B Linux test
  evidence") — contained the unsanitized A1 public IP; preserved, now
  superseded (see §2).
- New review branch `phase2c-security-ci` created from ff05f4a (remote main).
  Local main left as-is; all prior work preserved on its branches.

## 2. Evidence sanitization (Task 2)

- Unpublished evidence located: `results/phase2b-linux-test.md` at 3d85926 and
  the report/plan files at 1506c45 — all carried the watcher host's public IP
  (`<A1-PUBLIC-IP>`) and alias (`<WATCHER-A1>`) or their absence.
- Raw (unsanitized) copies preserved OUTSIDE the public repo at
  `G:\AI\oracle-a1-evidence-private\` (phase2b-linux-test-RAW.md,
  phase2-verification-report-RAW.md, phase2c-plan-RAW.md).
- Published copy (this branch): host → `<WATCHER-A1>` (alias redacted),
  IP → redacted (neutral placeholder note added).
- Reachability proof: `git merge-base --is-ancestor` shows 3d85926 and 1506c45
  are NOT ancestors of the published branch; `git grep <A1-PUBLIC-IP>` over
  ff05f4a..HEAD = clean; no published-history rewrite (no force push).
- Re-scan after sanitization (Task 7): only remaining infra-adjacent string is
  an explicitly-labelled fake key in tests (see §4).

## 3. Files added or modified (vs main/ff05f4a)

| File | Type | Purpose |
| --- | --- | --- |
| `.github/workflows/ci.yml` | new | R1 CI (permissions, timeout, concurrency, matrix) + R3 shell checks |
| `AGENTS.md` | new | R6 cross-agent guidance |
| `docs/AGENT-INTEGRATION.md` | mod | R6 Hermes-specific section + compatibility classification table |
| `tests/test_launcher.py` | mod | R4 expanded mock coverage (5→18 tests) |
| `results/phase2b-linux-test.md` | new | Sanitized Phase 2B Linux evidence |

NOT changed (verified): `scripts/a1_launcher.py`, `scripts/*.sh` behavior,
`SKILL.md`, `assets/*`, `agents/*`, references.

## 4. Security findings

- [LOW] `tests/test_launcher.py` contains a clearly-fake SSH public key
  (`ssh-ed25519 AAAAC3Nz… FakeKeyForUnitTestPurpose`) — public key material,
  not private; acceptable in tests, noted for completeness.
- [LOW] Sanitized evidence uses placeholder text; the raw IP/alias live only
  in `G:\AI\oracle-a1-evidence-private\` (local, outside repo).
- [INFO] `.gitignore` `*.key` rule is broad but no tracked file is shadowed
  (verified by check-ignore over tracked files in the Phase 2 gate).
- No OCI credentials, no secrets, no tokens, no live OCIDs in any published
  file (full-history strong-secret scan: 0 hits; publish-set scan: only the
  fake test key).

## 5. Before/after test coverage

Before (Phase 2, 5 tests): dry-run, existing-A1 hold, pending hold,
success-marker hold, capacity classification.

After (18 tests): the above plus
- launch accepted → pending.json + retry-token persisted pre-API-call, echoed
  into the call, NoneRetryStrategy used, shape/OCPU/RAM/boot asserted
- confirmed out-of-host-capacity → marker cleared (retryable)
- ambiguous ServiceError (InternalError) → marker retained, result 'hold'
- unexpected SDK exception (RuntimeError) → marker retained, result 'hold'
- storage guard: 100 boot + 15 block + 100 planned = 215 > 200 → RuntimeError
  BEFORE any launch call; 90 + 10 = 200 exact → accepted
- duplicate prevention: TERMINATING A1 ignored (not a blocker); RUNNING target
  → success.txt written, notified.txt NOT written when Telegram unconfigured
- Telegram delivery failure → success marker still recorded, notified marker
  withheld
- fail-closed config: wrong shape → ValueError; missing key file →
  FileNotFoundError (documented inconsistency: other bad-field paths raise
  ValueError — see §10); malformed key format → ValueError
- POSIX marker permissions (0600 pending.json, 0700 state dir) — skipped on
  non-POSIX, asserted on Linux/CI

## 6. GitHub Actions results (Task 9)

- **Workflow run URL**: https://github.com/harryin09-labs/oracle-a1-always-free-provisioner/actions/runs/46407202334
- **Run ID**: 46407202334 · commit 0ed9b26 · trigger pull_request (PR #1)
- **Runner**: `ubuntu-latest` (GitHub-hosted; x86_64 standard runner)
- **Matrix results**:
  - unit-tests 3.11 — pass · `Ran 18 tests in 0.014s / OK`
  - unit-tests 3.12 — pass · `Ran 18 tests in 0.010s / OK`
  - unit-tests 3.13 — pass · `Ran 18 tests in 0.010s / OK`
  - shell-checks — pass (10s)
- **Totals**: 18 passed, 0 failed, 0 skipped per Python version (3.11–3.13);
  Windows local run had 1 skipped (POSIX-only test) — CI/Linux: 0 skips.
- **ShellCheck** v0.11.0: ran on both scripts; no warning/error lines emitted
  for either script (clean exit) — `bash -n` gate passed first.
- **Conclusion**: all 4 jobs ✓; PR checks `pass` (gh pr checks: 4/4 pass).

## 7. Agent compatibility findings (Task 6 / R6)

- **Verified**: ChatGPT Skills — `agents/openai.yaml` (OpenAI manifest,
  interface + policy), icon paths resolve.
- **Structural**: Hermes — layout matches the skill model; **SKILL.md has NO
  YAML frontmatter** (first line is blank, second is `# Oracle A1…`). Hermes'
  native loader expects YAML frontmatter; import without it depends on the
  importer accepting markdown-only skills. REQUIRED CHANGE (separate item, not
  applied here — would modify SKILL.md): add a minimal YAML frontmatter block
  (`name`, `description`) to SKILL.md, or ship a Hermes-only wrapper.
  Documented in docs/AGENT-INTEGRATION.md.
- **Structural**: Claude Code — AGENTS.md now present and honoured.
- **Unverified**: OpenCode, Antigravity — no repo marker; import untested.

## 8. Original provisioning source integrity

- `scripts/a1_launcher.py`: git blob at ff05f4a = `4e19cd3f…3439`; working
  tree `git hash-object` = `4e19cd3f…3439` → **byte-identical** (provisioning
  logic untouched, per restriction).
- Shell scripts unmodified (CI validates syntax only; no behavior change).
- `git diff ff05f4a -- scripts/a1_launcher.py` = empty.

## 9. Pull request URL

- **PR #1 (open, not merged)**: https://github.com/harryin09-labs/oracle-a1-always-free-provisioner/pull/1
- Branch: phase2c-security-ci (0ed9b26) → main (ff05f4a). 5 files, +457/−7.
- CI green on the PR head commit.

## 10. Remaining risks and blockers

- R2 (deferred here, minor): the prior gate's pushed branch
  `phase2c-ci-verification` (1506c45) still carries the raw IP in its
  results files — acceptable if that branch is later deleted; note it is a
  separate published ref.
- [documented, not fixed — restriction honored] `read_config` raises raw
  `FileNotFoundError` for a missing SSH key file while sibling bad-field
  paths raise `ValueError`; fail-closed either way (main exits 1). Test
  documents it; provisioning logic intentionally untouched.
- ShellCheck is report-only in CI (0 warnings currently, so functionally
  blocking-safe) — a future policy decision may gate on it.
- WSL2 not repaired (per restriction); x86_64 evidence now comes from CI
  (ubuntu-latest), aarch64 from the A1 run (b5b3dd2f… sync tarball, 18/18 OK).
- CI runner arch recorded as standard `ubuntu-latest` (GitHub x86_64 pool);
  no self-hosted or paid runner used.
- R5 (unused `ACTIVE` set) and R7 (WSL repair) deferred per gate.

## 11. Verdict

**CONDITIONAL PASS**

- All four remediation items (R1, R3, R4, R6) implemented and verified.
- CI green (4/4 jobs, 18/18 tests × 3 Python versions, ShellCheck clean).
- Provisioning logic byte-identical; no credentials exposed; no live OCI
  calls; no merge, no release, no license, no force push.
- Conditions for full PASS: (a) merge PR #1 when approved; (b) resolve the
  SKILL.md frontmatter decision for Hermes import (documented); (c) decide
  the read_config error-type inconsistency (currently documented, unfixed by
  design of this gate); (d) optionally delete the superseded
  `phase2c-ci-verification` branch.

## 12. Readiness recommendation for Phase 2E

**Proceed to Phase 2E** — recommend scope: (1) SKILL.md YAML frontmatter
variant (Hermes) as the single compatibility close-out; (2) merge PR #1;
(3) optional: convert ShellCheck to a blocking gate now that it is clean;
(4) tag the first stable release only after security review sign-off and
maintainer approval (per CHANGELOG gate), alongside the deferred R5/R7.
