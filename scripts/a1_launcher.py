#!/usr/bin/env python3
"""OCI A1 Always Free launcher. Default: audit only; --launch explicitly submits.

Requires `pip install oci`, OCI instance-principal IAM permissions, and a JSON config.
"""
import argparse
import fcntl
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
import urllib.parse
import urllib.request
import uuid

log = logging.getLogger('oracle-a1')
ACTIVE = {'CREATING', 'PROVISIONING', 'STARTING', 'RUNNING', 'STOPPING', 'STOPPED', 'MOVING', 'UPDATING'}
IGNORED = {'TERMINATED'}
TERMINAL_WORK = {'SUCCEEDED', 'FAILED', 'CANCELED'}


def read_config(path):
    c = json.loads(Path(path).read_text())
    mandatory = ('region','compartment_id','availability_domain','image_id','subnet_id','ssh_public_key_file','instance_name')
    for field in mandatory:
        if not isinstance(c.get(field), str) or not c[field].strip():
            raise ValueError('Missing/invalid config field: ' + field)
    if c.get('shape') != 'VM.Standard.A1.Flex' or c.get('ocpus') != 2 or c.get('memory_gbs') != 12 or c.get('boot_volume_gbs') != 100:
        raise ValueError('Fail-closed: expected A1.Flex 2 OCPU, 12 GB RAM, 100 GB boot')
    if c.get('total_storage_limit_gbs', 200) != 200:
        raise ValueError('Storage limit must be 200 GB')
    if c.get('region') not in c['image_id'] or c['region'] not in c['subnet_id']:
        raise ValueError('Image/subnet do not match selected region')
    public_key = Path(c['ssh_public_key_file']).read_text().strip()
    if len(public_key.split()) < 2 or public_key.split()[0] not in ('ssh-rsa','ssh-ed25519','ecdsa-sha2-nistp256'):
        raise ValueError('Invalid SSH public key')
    c['ssh_key'] = public_key
    return c


def notify(cfg, message):
    path = cfg.get('telegram_env_file')
    if not path:
        log.info('Telegram not configured; check status manually')
        return False
    try:
        values = dict(line.split('=',1) for line in Path(path).read_text().splitlines() if '=' in line)
        token = values['TELEGRAM_BOT_TOKEN'].strip()
        chat = values['TELEGRAM_CHAT_ID'].strip()
        if not token or not chat:
            raise ValueError('Empty Telegram credentials')
        data = urllib.parse.urlencode({'chat_id':chat, 'text':message}).encode()
        req = urllib.request.Request('https://api.telegram.org/bot'+token+'/sendMessage', data=data, method='POST')
        with urllib.request.urlopen(req, timeout=15) as response:
            return bool(json.loads(response.read()).get('ok'))
    except Exception as exc:
        # Never log exception text: URLs may include bot tokens.
        log.warning('Telegram failed: %s', type(exc).__name__)
        return False


def is_capacity_error(exc):
    # Explicit, known negative response only; unknown failures are ambiguous.
    return (getattr(exc, 'status', None) in (400,409,500)
            and any(term in str(getattr(exc,'message','')).lower()
                    for term in ('out of host capacity', 'out of capacity', 'outofhostcapacity')))


def list_all(oci, method, **kwargs):
    items = oci.pagination.list_call_get_all_results(method, **kwargs).data
    if not isinstance(items, list):
        raise RuntimeError('Invalid OCI inventory response; fail closed')
    return items


def work_inventory(oci, client, compartment):
    requests = list_all(oci, client.list_work_requests, compartment_id=compartment)
    ids = set()
    for request in requests:
        if (not isinstance(request.id, str) or not request.id or request.id in ids
                or not isinstance(request.status, str) or not request.status
                or not isinstance(request.operation_type, str) or not request.operation_type):
            raise RuntimeError('Invalid or duplicate work request; fail closed')
        ids.add(request.id)
    return requests


def launch_ids(requests):
    return {r.id for r in requests if r.operation_type == 'LaunchInstance'}


def has_unresolved_work(requests):
    # Unknown states are not terminal. Block any unresolved Compute work,
    # including requests from another client, not just this local timer.
    return any(r.status not in TERMINAL_WORK for r in requests)


def resource_inventory(oci, block, instances, cfg):
    # Scope is the configured compartment/AD only. Independently audit the
    # entire tenancy before operating the launcher, as required by SKILL.md.
    boots = list_all(oci, block.list_boot_volumes,
                     availability_domain=cfg['availability_domain'],
                     compartment_id=cfg['compartment_id'])
    volumes = list_all(oci, block.list_volumes, compartment_id=cfg['compartment_id'])
    active = lambda item: item.lifecycle_state not in IGNORED
    def volume_record(v):
        if not v.id or not v.lifecycle_state or not isinstance(v.size_in_gbs, int) or v.size_in_gbs <= 0:
            raise RuntimeError('Invalid volume inventory; fail closed')
        return [v.id, v.lifecycle_state, v.size_in_gbs]
    inventory = {
        'instances': sorted([x.id, x.shape, x.lifecycle_state] for x in instances if active(x)),
        'boots': sorted(volume_record(v) for v in boots if active(v)),
        'volumes': sorted(volume_record(v) for v in volumes if active(v)),
    }
    for records in inventory.values():
        if any(not all(r) for r in records) or len({r[0] for r in records}) != len(records):
            raise RuntimeError('Invalid resource inventory; fail closed')
    return inventory


def storage_used(inventory):
    return sum(v[2] for kind in ('boots', 'volumes') for v in inventory[kind])


def write_pending(path, record):
    # Atomic replacement; a crash before or during submission must not
    # produce an apparently clear marker. No local identifiers are logged.
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(record, f)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def marker_target(cfg):
    return {k: cfg[k] for k in ('region', 'compartment_id', 'availability_domain',
                               'instance_name', 'shape', 'image_id', 'subnet_id')}


def work_id_from_error(exc):
    # A request ID is NOT a work request ID. Only the explicit header is
    # eligible for automatic correlation. Missing/ambiguous IDs hold.
    headers = getattr(exc, 'headers', None) or {}
    for key, value in headers.items():
        if key.lower() == 'opc-work-request-id' and isinstance(value, str) and value.strip():
            return value.strip()
    return None


def reconcile_capacity(cfg, pending, oci, work, requests, compute, block, record, operator_id):
    if record.get('outcome') != 'capacity' or record.get('target') != marker_target(cfg):
        log.warning('HOLD: legacy, ambiguous or mismatched pending marker; manual review required')
        return 'hold'
    receipt_id = record.get('work_request_id')
    if receipt_id and operator_id and receipt_id != operator_id:
        log.warning('HOLD: operator work request does not match API receipt')
        return 'hold'
    request_id = receipt_id or operator_id
    if not request_id:
        log.warning('HOLD: no correlated work request ID; inspect OCI and use explicit reconciliation')
        return 'hold'
    baseline = record.get('launch_work_ids')
    if not isinstance(baseline, list) or not all(isinstance(i, str) and i for i in baseline):
        log.warning('HOLD: missing work-request baseline')
        return 'hold'
    if has_unresolved_work(requests) or launch_ids(requests) - set(baseline) != {request_id}:
        log.warning('HOLD: active, missing, historical or multiple new work requests')
        return 'hold'
    if not any(r.id == request_id and r.status == 'FAILED' for r in requests):
        log.warning('HOLD: work request list does not confirm terminal failure')
        return 'hold'
    request = work.get_work_request(work_request_id=request_id).data
    if (request.id != request_id or request.compartment_id != cfg['compartment_id']
            or request.operation_type != 'LaunchInstance' or request.status != 'FAILED'
            or not request.time_finished or request.resources != []):
        log.warning('HOLD: work request is not a clean, terminal failure')
        return 'hold'
    # Re-read resources after fetching terminal work status. A leftover
    # instance, volume, or unrelated change blocks automatic reconciliation.
    instances = list_all(oci, compute.list_instances, compartment_id=cfg['compartment_id'])
    inventory = resource_inventory(oci, block, instances, cfg)
    if inventory != record.get('inventory') or storage_used(inventory) + 100 > 200:
        log.warning('HOLD: resource inventory changed or storage budget exceeded')
        return 'hold'
    # Check again for a concurrent request before clearing evidence.
    latest = work_inventory(oci, work, cfg['compartment_id'])
    if (has_unresolved_work(latest) or launch_ids(latest) - set(baseline) != {request_id}
            or not any(r.id == request_id and r.status == 'FAILED' for r in latest)):
        log.warning('HOLD: work request inventory changed during reconciliation')
        return 'hold'
    pending.unlink()
    log.info('RECONCILED: terminal failed launch, unchanged inventory; no launch this run')
    return 'reconciled'


def execute(cfg, state, launch=False, oci_module=None, reconcile_work_request_id=None):
    if launch and reconcile_work_request_id:
        raise ValueError("Reconciliation and launch are mutually exclusive")
    if oci_module is None:
        import oci as oci_module
    oci = oci_module
    state.mkdir(parents=True, exist_ok=True)
    pending, success, notified = [state / x for x in ('pending.json','success.txt','notified.txt')]
    signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
    compute = oci.core.ComputeClient({'region': cfg['region']}, signer=signer)
    existing = list_all(oci, compute.list_instances, compartment_id=cfg['compartment_id'])
    a1 = [x for x in existing if x.shape == cfg['shape'] and x.lifecycle_state not in IGNORED]
    if a1:
        for x in a1:
            log.info('Existing A1: %s %s', x.display_name, x.lifecycle_state)
        target = next((x for x in a1 if x.display_name == cfg['instance_name'] and x.lifecycle_state == 'RUNNING'), None)
        if target:
            success.write_text(target.id+'\n')
            success.chmod(0o600)
            # Preserve pending evidence even when a RUNNING target is visible.
            if not notified.exists() and notify(cfg, 'Oracle A1 RUNNING\nName: '+target.display_name+'\nOCID: '+target.id+'\n2 OCPU / 12 GB / 100 GB'):
                notified.write_text(target.id+'\n')
                notified.chmod(0o600)
            log.info('SUCCESS: target A1 is running')
        else:
            log.info('HOLD: another A1 exists; inspect before attempting again')
        return 'existing'
    if success.exists():
        log.warning('SUCCESS MARKER EXISTS but no A1 seen; fail closed for manual review')
        return 'hold'
    work = oci.work_requests.WorkRequestClient({'region': cfg['region']}, signer=signer)
    requests = work_inventory(oci, work, cfg['compartment_id'])
    if has_unresolved_work(requests):
        log.warning('HOLD: unresolved Compute work request exists')
        return 'hold'
    if pending.exists():
        if not launch and not reconcile_work_request_id:
            log.warning('PENDING LAUNCH; dry-run does not clear markers')
            return 'hold'
        try:
            record = json.loads(pending.read_text())
        except (ValueError, OSError):
            log.warning('HOLD: unreadable pending marker; manual review required')
            return 'hold'
        if not isinstance(record, dict) or record.get('outcome') != 'capacity':
            log.warning('HOLD: ambiguous or legacy pending marker; manual review required')
            return 'hold'
        block = oci.core.BlockstorageClient({'region': cfg['region']}, signer=signer)
        return reconcile_capacity(cfg, pending, oci, work, requests, compute, block,
                                  record, reconcile_work_request_id)
    if reconcile_work_request_id:
        log.warning('HOLD: no pending marker to reconcile')
        return 'hold'
    log.info('TARGET: %s / 2 OCPU / 12 GB / 100 GB',cfg['instance_name'])
    if not launch:
        log.info('DRY RUN PASS; launch API not called')
        return 'dry-run'
    # Production only: independently audit ALL compartments, volumes, backups, quotas,
    # free eligibility and account usage before enabling the launcher (see SKILL.md).
    block = oci.core.BlockstorageClient({'region':cfg['region']}, signer=signer)
    inventory = resource_inventory(oci, block, existing, cfg)
    consumed = storage_used(inventory)
    if consumed + 100 > 200:
        raise RuntimeError('Storage protection: compartment allocation would exceed 200 GB')
    log.info('Compartment storage %s GB; planned total %s GB',consumed,consumed+100)
    # Recheck after inventory reads, immediately before preparing the launch.
    latest = work_inventory(oci, work, cfg['compartment_id'])
    if has_unresolved_work(latest) or launch_ids(latest) != launch_ids(requests):
        log.warning('HOLD: work requests changed during preflight')
        return 'hold'
    details = oci.core.models.LaunchInstanceDetails(
        compartment_id=cfg['compartment_id'], availability_domain=cfg['availability_domain'],
        display_name=cfg['instance_name'], shape=cfg['shape'],
        shape_config=oci.core.models.LaunchInstanceShapeConfigDetails(ocpus=2, memory_in_gbs=12),
        source_details=oci.core.models.InstanceSourceViaImageDetails(image_id=cfg['image_id'],boot_volume_size_in_gbs=100),
        create_vnic_details=oci.core.models.CreateVnicDetails(subnet_id=cfg['subnet_id'], assign_public_ip=True),
        metadata={'ssh_authorized_keys':cfg['ssh_key']},
        freeform_tags={'managed-by':'oracle-a1-free-provisioner'})
    token = str(uuid.uuid4())
    # Persist intent before API submission; if connection drops, do NOT blindly retry.
    record = {'opc_retry_token': token, 'target': marker_target(cfg),
              'outcome': 'submitted', 'launch_work_ids': sorted(launch_ids(latest)),
              'inventory': inventory}
    write_pending(pending, record)
    try:
        response = compute.launch_instance(details, opc_retry_token=token,
            retry_strategy=oci.retry.NoneRetryStrategy())
    except oci.exceptions.ServiceError as exc:
        if is_capacity_error(exc):
            record['outcome'] = 'capacity'
            record['work_request_id'] = work_id_from_error(exc)
            write_pending(pending, record)
            log.warning('Out of host capacity; pending retained until terminal reconciliation')
            return 'hold'
        log.error('OCI launch failure: HTTP %s code=%s; pending marker retained',exc.status,exc.code)
        return 'hold'
    except Exception as exc:
        log.error('Ambiguous launch outcome (%s): pending marker retained', type(exc).__name__)
        return 'hold'
    log.info('LAUNCH ACCEPTED: state=%s; next run will confirm RUNNING',response.data.lifecycle_state)
    return 'accepted'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--config', required=True)
    p.add_argument('--state-dir', default=str(Path.home()/'.oracle-a1-provisioner'))
    scope = p.add_mutually_exclusive_group()
    scope.add_argument('--launch', action='store_true', help='Submit real OCI launch request')
    scope.add_argument('--reconcile-work-request-id', help='Operator-verified ID for a capacity failure; reconciliation only, never launch')
    args=p.parse_args()
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    state=Path(args.state_dir).expanduser()
    state.mkdir(parents=True,exist_ok=True)
    os.chmod(state,0o700)
    with (state/'lock').open('w') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            log.info('Another run is active; skipping')
            return
        try: result=execute(read_config(args.config),state,launch=args.launch,
                            reconcile_work_request_id=args.reconcile_work_request_id)
        except Exception as exc:
            log.error('Preflight / runtime error (%s); no automatic recovery', type(exc).__name__)
            sys.exit(1)
        log.info('RESULT: %s',result)
        if result == 'hold': sys.exit(2)

if __name__=='__main__':
    main()
