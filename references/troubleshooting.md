# Common failure signatures and remedies

- `NotAuthorizedOrNotFound` on an existing Compute OCID: instance principal may authenticate but lack appropriate dynamic-group IAM policies. Inspect exact membership and policy statements; allow propagation and retest.
- `Out of host capacity` (often HTTP 500): capacity shortage. An explicit error does not prove the asynchronous request is terminal; keep the pending marker. Quota availability ≠ physical capacity. See reconciliation below.
- `list_boot_volumes() takes 1 positional argument but 3 were given`: OCI Python SDK uses named `availability_domain=` and `compartment_id=`.
- OCI Resource Scheduler `START_RESOURCE` targeting `fnfunc` with repeated FAILED work requests: it does not invoke Function code; choose systemd watcher or a supported function triggering mechanism.
- `pending.json` exists: possible accepted/lost launch response. Investigate Console and OCI APIs carefully. Do not silently auto-clear after a fixed timeout.
- `success.txt` exists but no A1 visible: fail closed; investigate deletion, region mismatch, access, and consistency.
- `a1-notified` missing: Telegram delivery may retry; no Telegram secret in logs. Any HTTP exception can contain credential-bearing URL; print only exception type.
- `systemctl show` pager stuck `lines ... (END)`: press `q`, use `--no-pager`.
- Cloud Shell SSH private key missing: run SSH from machine storing the key; do not paste private key in chat.
- `Subscription: null` from `oci iam tenancy get`: not proof of Free/PAYG; verify account plan in Console.
- Public SSH rule 0.0.0.0/0: operationally possible but riskier than a trusted-IP CIDR; narrow when safely possible.
- Unhealthy 1GB E2: swap use, OOM or disk exhaustion can affect n8n; limit watcher frequency, use one-shot, and audit resources.

## Safe capacity-error reconciliation (OCI-03R)

A live capacity failure can return HTTP 500 while a corresponding `LaunchInstance`
work request remains `ACCEPTED` at zero progress and no instance/volume is visible.
This is an unresolved operation, **not** permission to retry. The launcher queries
all paginated Compute work requests in the configured compartment before a launch
and blocks nonterminal or unknown statuses, including requests from other clients.
It also preserves terminating instances and volumes in the safety inventory until
they are terminal.

The pending marker privately records the target configuration, pre-launch work
request IDs, instance/volume inventory, retry token and (when supplied in the
error headers) the exact work-request ID. It is written before the API call and
retained on all errors. A normal dry-run never clears a capacity marker. An approved
live timer can reconcile only an API-receipt-correlated work request; it cannot
guess the association from timestamps or from an empty list.

If a capacity error returned no `opc-work-request-id`, stop the live timer and
correlate the request from OCI Console, request timestamp, logs/errors and audit
evidence. Check all compartments/ADs, boot and block volumes, and billing/Free Tier
eligibility again. Use the following read-only OCI CLI queries from authorized
Cloud Shell (replace placeholders locally; never publish real identifiers):

```bash
oci work-requests work-request list --compartment-id REPLACE_COMPARTMENT_OCID --all
oci work-requests work-request get --work-request-id REPLACE_VERIFIED_WORK_REQUEST_OCID
oci work-requests work-request-error list --work-request-id REPLACE_VERIFIED_WORK_REQUEST_OCID --all
oci work-requests work-request-log-entry list --work-request-id REPLACE_VERIFIED_WORK_REQUEST_OCID --all
```

Only after the operator has independently confirmed the request belongs to the
recorded capacity failure, use the approved watcher host and execute:

```bash
~/a1-watcher-env/bin/python ~/a1_launcher.py --config ~/a1-config.json   --reconcile-work-request-id REPLACE_VERIFIED_WORK_REQUEST_OCID
```

This explicit mode never launches. The launcher requires a matching target and
pre-launch marker, exactly one new LaunchInstance request with the verified ID,
consistent FAILED status in list/get responses, a finished timestamp, no reported
resources, no other unresolved work requests, and an unchanged instance and
volume inventory within the 200 GB storage guard. If any check fails it holds.
A successful reconciliation removes the pending marker, returns reconciled and
does not call launch; the next separately approved live timer run may attempt
again. Unknown, missing, canceled, succeeded, legacy or ambiguous markers require
manual investigation. Do not invent a work-request ID or recreate/delete markers
to force a retry. Existing RUNNING targets retain pending evidence and the success
marker prevents another launch.

This runtime check is limited to the configured compartment/AD, not a tenancy-wide
lock or guarantee against other provisioners, eventual consistency, incomplete
permissions or billing changes. Keep a single authorized provisioning writer,
verify WorkRequestClient list/get access and preserve an independent tenancy-wide
audit. A stuck request can remain on hold indefinitely; use Oracle Support Chat
or Cloud Customer Connect for Free Tier help rather than upgrading or bypassing
the guard. See Oracle's [Compute Work Requests CLI reference](https://docs.oracle.com/en-us/iaas/tools/oci-cli/latest/oci_cli_docs/cmdref/work-requests.html)
and [Python WorkRequestClient documentation](https://docs.oracle.com/en-us/iaas/tools/python/latest/api/work_requests/client/oci.work_requests.WorkRequestClient.html).
