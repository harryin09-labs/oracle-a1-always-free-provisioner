# Phase 2D — Task 1: Public Exposure Reconciliation (obsolete branch)

Date: 2026-11-30 (IST)

## Obsolete branch inspected
- `origin/phase2c-ci-verification` @ 1506c45 (superseded by `phase2c-security-ci` / PR #1)
- Delta vs main (ff05f4a): 5 paths (tests.yml, CHANGELOG.md, 3 results/* files)

## Infrastructure identifiers still publicly reachable (masked)
| File (on obsolete branch) | Exposure |
| --- | --- |
| `results/phase2b-linux-test.md` (unsanitized RAW copy was pushed here) | A1 public IP `130.210.<MASKED>` + host alias `<ALIAS>` (line 4) |
| `results/phase2-verification-report.md` | A1 public IP `130.210.<MASKED>` (finding line) + alias `<ALIAS>` |
| `results/phase2c-plan.md`, `.github/workflows/tests.yml`, `CHANGELOG.md` | none |

These identifiers are LOW sensitivity (public IP + internal alias of the user's
own A1 host), but they are publicly fetchable today via the branch/commit SHAs.

## Evidence preserved outside the repository
- `G:\AI\oracle-a1-evidence-private\` (3 RAW files: phase2b-linux-test-RAW.md,
  phase2-verification-report-RAW.md, phase2c-plan-RAW.md) — verified present.
- Sanitized copies now live on `phase2c-security-ci` (PR #1), so the raw
  values on the obsolete branch are fully superseded.

## Prepared deletion command (NOT executed — separate approval required)
```
git push origin --delete phase2c-ci-verification
```

## Limitations of branch deletion
- Deleting the branch removes the *reference*, not the objects: commits
  3d85926/1506c45 stay fetchable by full SHA until GitHub garbage-collects
  unreachable objects (timing not guaranteed; can be days to months).
- GitHub's web UI search, Actions run logs (the obsolete branch ran no
  Actions — no logs exist), and CDN/edge caches may still serve the old
  content briefly.
- Any fork of the repo keeps its own copy (verified: no forks to check
  beyond this private repo — it is the sole remote in use).
- GitHub Support "purge unreachable objects" is only worth requesting if
  the user wants *erasure*, not just unreachability. For a public IP +
  internal alias, branch deletion + supersession is proportionate; Support
  intervention is OPTIONAL.

## Recommendation
Approve the prepared deletion command. Support intervention: not required,
optional if erasure is desired.
