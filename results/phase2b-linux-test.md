# Phase 2B — Canonical Linux Test Verification

Date: 2026-11-30 (IST)
Host: Oracle A1 (`<WATCHER-A1>` — host alias redacted; public IP redacted) — aarch64, Ubuntu 24.04, Python 3.12.3
Source: `main` @ ff05f4a (`docs: prepare unreleased enhancement changelog`)

> Sanitization note: the raw evidence (kept outside the public repo, at
> `G:\AI\oracle-a1-evidence-private\phase2b-linux-test-RAW.md`) carries the
> watcher host's alias and public IP. This published copy replaces those
> with neutral placeholders `<WATCHER-A1>` and `<A1-PUBLIC-IP>` so that
> pushing it does not leak infrastructure identifiers.

## Why A1

`fcntl` is POSIX-only; the Windows host (Python 3.12.0, CPython) cannot import it,
so the canonical test command `python3 -m unittest discover -s tests -v` fails at
import time on Windows. WSL2 was unavailable on the Windows host
(`Failed to attach disk ... ext4.vhdx — E_ACCESSDENIED`, needs admin).
The Oracle A1 is a live ARM64 Linux host with Python 3.12, so it is the
canonical Linux verification target.

## Transfer integrity

- Source: `git archive --format=tar -o oracle-a1-phase2b-main.tar main` (commit ff05f4a)
- SHA-256 (local, tarball):
  `a1c7efe95ea3c6f9c11beaa63365e312d3a8fbb814bdf02f54176f2b6a87bb49`
- SHA-256 after `scp` to the A1 host's `/home/ubuntu/` (byte-identical):
  `a1c7efe95ea3c6f9c11beaa63365e312d3a8fbb814bdf02f54176f2b6a87bb49`
- Hashes match. Extracted to `/tmp/oracle-a1-2b` (isolated from any repo checkout).

## Command (exact)

```
cd /tmp/oracle-a1-2b && python3 -c 'import fcntl; print("fcntl present")' \
  && python3 -m unittest discover -s tests -v
```

## Actual output (verbatim)

```
fcntl present
test_capacity_classification (test_launcher.TestLauncher.test_capacity_classification) ... ok
test_dry_run_no_launch (test_launcher.TestLauncher.test_dry_run_no_launch) ... ok
test_existing_a1_holds (test_launcher.TestLauncher.test_existing_a1_holds) ... ok
test_pending_holds (test_launcher.TestLauncher.test_pending_holds) ... PENDING LAUNCH; no A1 visible; fail closed for manual reconciliation
ok
test_success_marker_holds (test_launcher.TestLauncher.test_success_marker_holds) ... SUCCESS MARKER EXISTS but no A1 seen; fail closed for manual review
ok
----------------------------------------------------------------------
Ran 5 tests in 0.003s
OK
```

## Result

- 5 tests run: 5 ok, 0 failures, 0 errors, 0 skips.
- No test or source file was modified on the A1 (extracted archive, not a clone).
- This closes the "canonical Linux test run" item that was UNVERIFIED in the
  Phase 2 review.

## Notes / limitations

- Tests mock the OCI SDK; live OCI compatibility, account eligibility and
  capacity are NOT verified (per SKILL.md test limitations).
- aarch64 was the tested architecture; x86_64 Linux (e.g. a GitHub Actions
  runner) is covered by the Phase 2C CI workflow.
- The A1 host also uses its own Python 3.12.3; no `oci` package was installed
  for this run (tests do not require it).
