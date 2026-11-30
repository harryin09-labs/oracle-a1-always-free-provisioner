import importlib.util
from pathlib import Path
import tempfile
import types
import unittest
import os
import json

P = Path(__file__).parents[1] / 'scripts' / 'a1_launcher.py'
spec = importlib.util.spec_from_file_location('launcher', P)
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)

class FakeOci:
    class auth:
        class signers:
            class InstancePrincipalsSecurityTokenSigner:
                pass
    class retry:
        class NoneRetryStrategy:
            def __call__(self): return None
    class exceptions:
        class ServiceError(Exception):
            def __init__(self, status=None, code=None, message=None):
                super().__init__(message or 'ServiceError')
                self.status = status
                self.code = code
                self.message = message
    def __init__(self, instances=(), boot_volumes=(), volumes=(),
                 launch_result=None, launch_error=None):
        self.instances = list(instances)
        self.boot_volumes = list(boot_volumes)
        self.volumes = list(volumes)
        self.launch_result = launch_result
        self.launch_error = launch_error
        self.launch_calls = []
        outer = self
        class ComputeClient:
            def __init__(self, *args, **kwargs): pass
            def list_instances(self, **kwargs): return types.SimpleNamespace(data=outer.instances)
            def launch_instance(self, details, **kwargs):
                outer.launch_calls.append({'details': details, 'kwargs': kwargs})
                if outer.launch_error is not None:
                    raise outer.launch_error
                return outer.launch_result
        class Pagination:
            @staticmethod
            def list_call_get_all_results(method, **kwargs): return method(**kwargs)
        class BlockstorageClient:
            def __init__(self, *args, **kwargs): pass
            def list_boot_volumes(self, **kwargs):
                return types.SimpleNamespace(data=list(outer.boot_volumes))
            def list_volumes(self, **kwargs):
                return types.SimpleNamespace(data=list(outer.volumes))
        class models:
            class LaunchInstanceDetails:
                def __init__(self, **kw): self.__dict__.update(kw)
            class LaunchInstanceShapeConfigDetails:
                def __init__(self, **kw): self.__dict__.update(kw)
            class InstanceSourceViaImageDetails:
                def __init__(self, **kw): self.__dict__.update(kw)
            class CreateVnicDetails:
                def __init__(self, **kw): self.__dict__.update(kw)
        self.core = types.SimpleNamespace(ComputeClient=ComputeClient,
                                          BlockstorageClient=BlockstorageClient,
                                          models=models)
        self.pagination = Pagination

    def as_module(self):
        """FakeOci instances are used directly as the `oci_module` argument."""
        return self


def vol(size, state='AVAILABLE'):
    return types.SimpleNamespace(size_in_gbs=size, lifecycle_state=state)


def inst(state, name='max-free-a1', shape='VM.Standard.A1.Flex', iid='ocid-1'):
    return types.SimpleNamespace(shape=shape, lifecycle_state=state,
                                 display_name=name, id=iid)


class TestLauncher(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name)
        self.cfg = dict(region='ap-hyderabad-1',compartment_id='test',instance_name='max-free-a1',shape='VM.Standard.A1.Flex')

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_no_launch(self):
        fake=FakeOci()
        self.assertEqual(launcher.execute(self.cfg,self.state,False,fake),'dry-run')
        self.assertFalse((self.state/'pending.json').exists())

    def test_existing_a1_holds(self):
        x=types.SimpleNamespace(shape='VM.Standard.A1.Flex',lifecycle_state='PROVISIONING',display_name='max-free-a1',id='abc')
        self.assertEqual(launcher.execute(self.cfg,self.state,False,FakeOci([x])),'existing')

    def test_pending_holds(self):
        (self.state/'pending.json').write_text('{}')
        self.assertEqual(launcher.execute(self.cfg,self.state,False,FakeOci()),'hold')

    def test_success_marker_holds(self):
        (self.state/'success.txt').write_text('old')
        self.assertEqual(launcher.execute(self.cfg,self.state,False,FakeOci()),'hold')

    def test_capacity_classification(self):
        err=types.SimpleNamespace(status=500,message='Out of host capacity.')
        self.assertTrue(launcher.is_capacity_error(err))
        err.message='some ambiguous internal error'
        self.assertFalse(launcher.is_capacity_error(err))

    # ---------- helpers for launch-path tests ----------

    def full_cfg(self, tmp_state):
        pub = Path(tmp_state) / 'a1.pub'
        pubkey = 'ssh-ed25519 AAAAC3NzMyAAAArFakeKeyForUnitTestPurpose0123456789 test@example'
        pub.write_text(pubkey + '\n')
        cfg = {
            'region': 'ap-hyderabad-1',
            'compartment_id': 'ocid1.compartment.oc1..testcomp',
            'availability_domain': 'ap-hyderabad-1-AD-1',
            'instance_name': 'max-free-a1',
            'shape': 'VM.Standard.A1.Flex',
            'ocpus': 2,
            'memory_gbs': 12,
            'boot_volume_gbs': 100,
            'total_storage_limit_gbs': 200,
            'image_id': 'ocid1.image.oc1.ap-hyderabad-1.testimage',
            'subnet_id': 'ocid1.subnet.oc1.ap-hyderabad-1.testsubnet',
            'ssh_public_key_file': str(pub),
            'ssh_key': pubkey,  # normally injected by read_config()
            'telegram_env_file': None,
        }
        return cfg

    def ok_launch_result(self):
        return types.SimpleNamespace(
            data=types.SimpleNamespace(id='ocid1.instance.new', lifecycle_state='PROVISIONING'))

    # ---------- R4: expanded mock coverage ----------

    def test_launch_accepted_persists_pending_with_retry_token(self):
        cfg = self.full_cfg(self.state)
        fake = FakeOci(launch_result=self.ok_launch_result())
        res = launcher.execute(cfg, self.state, launch=True, oci_module=fake)
        self.assertEqual(res, 'accepted')
        self.assertEqual(len(fake.launch_calls), 1)
        call = fake.launch_calls[0]
        # retry token persisted before the API call and echoed into the call
        pending = json.loads((self.state / 'pending.json').read_text())
        self.assertEqual(call['kwargs'].get('opc_retry_token'), pending['opc_retry_token'])
        self.assertIn('opc_retry_token', pending)
        # NoneRetryStrategy was used (no implicit SDK retries)
        self.assertTrue(call['kwargs'].get('retry_strategy') is not None)
        # shape/config of the launched instance matches the deployment target
        d = call['details']
        self.assertEqual(d.shape, 'VM.Standard.A1.Flex')
        self.assertEqual(d.shape_config.ocpus, 2)
        self.assertEqual(d.shape_config.memory_in_gbs, 12)
        self.assertEqual(d.source_details.boot_volume_size_in_gbs, 100)

    def test_confirmed_capacity_error_clears_pending_marker(self):
        cfg = self.full_cfg(self.state)
        err = FakeOci.exceptions.ServiceError(status=500, code='OutofHostCapacity',
                                              message='Out of host capacity')
        fake = FakeOci(launch_error=err)
        res = launcher.execute(cfg, self.state, launch=True, oci_module=fake)
        self.assertEqual(res, 'capacity')
        self.assertFalse((self.state / 'pending.json').exists(),
                         'confirmed capacity error must clear the pending marker (retryable)')

    def test_ambiguous_api_failure_retains_pending_marker(self):
        cfg = self.full_cfg(self.state)
        err = FakeOci.exceptions.ServiceError(status=500, code='InternalError',
                                              message='Some ambiguous internal error')
        fake = FakeOci(launch_error=err)
        res = launcher.execute(cfg, self.state, launch=True, oci_module=fake)
        self.assertEqual(res, 'hold')
        self.assertTrue((self.state / 'pending.json').exists(),
                         'ambiguous ServiceError must retain the pending marker')

    def test_unexpected_sdk_error_retains_pending_marker(self):
        cfg = self.full_cfg(self.state)
        fake = FakeOci(launch_error=RuntimeError('socket connection dropped mid-response'))
        res = launcher.execute(cfg, self.state, launch=True, oci_module=fake)
        self.assertEqual(res, 'hold')
        self.assertTrue((self.state / 'pending.json').exists(),
                         'unexpected SDK exception must retain the pending marker')

    def test_storage_guard_blocks_when_exceeding_200gb(self):
        cfg = self.full_cfg(self.state)
        fake = FakeOci(boot_volumes=[vol(100, 'AVAILABLE')], volumes=[vol(15, 'AVAILABLE')])
        # 100 boot + 15 block + 100 planned = 215 > 200  -> RuntimeError
        with self.assertRaises(RuntimeError):
            launcher.execute(cfg, self.state, launch=True, oci_module=fake)
        self.assertEqual(len(fake.launch_calls), 0, 'guard must fail before any launch API call')

    def test_storage_guard_passes_at_exact_200gb(self):
        cfg = self.full_cfg(self.state)
        fake = FakeOci(boot_volumes=[vol(90, 'AVAILABLE')], volumes=[vol(10, 'AVAILABLE')],
                       launch_result=self.ok_launch_result())
        # 90 + 10 + 100 planned = exactly 200 -> allowed (consumed+100 > 200 is the guard)
        res = launcher.execute(cfg, self.state, launch=True, oci_module=fake)
        self.assertEqual(res, 'accepted')

    def test_terminating_instances_are_ignored_as_duplicates(self):
        cfg = self.full_cfg(self.state)
        # A TERMINATING A1 is in IGNORED set -> must not block a fresh launch
        fake = FakeOci(instances=[inst('TERMINATING')], launch_result=self.ok_launch_result())
        res = launcher.execute(cfg, self.state, launch=True, oci_module=fake)
        self.assertEqual(res, 'accepted')

    def test_existing_running_target_writes_success_marker(self):
        cfg = self.full_cfg(self.state)
        fake = FakeOci(instances=[inst('RUNNING', name='max-free-a1', iid='ocid1.instance.run')])
        res = launcher.execute(cfg, self.state, launch=False, oci_module=fake)
        self.assertEqual(res, 'existing')
        self.assertEqual((self.state / 'success.txt').read_text().strip(), 'ocid1.instance.run')
        self.assertFalse((self.state / 'notified.txt').exists(),
                         'Telegram not configured -> notify() returns False -> notified marker must NOT be written; '
                         'success marker must still be written')

    def test_existing_running_target_telegram_failure_still_records_success(self):
        cfg = self.full_cfg(self.state)
        envf = Path(self.state) / 'tg.env'
        envf.write_text('TELEGRAM_BOT_TOKEN=123456:FAKE\nTELEGRAM_CHAT_ID=42\n')
        cfg['telegram_env_file'] = str(envf)
        fake = FakeOci(instances=[inst('RUNNING', name='max-free-a1', iid='ocid1.instance.run')])
        # force Telegram delivery to fail without touching the network
        import urllib.request as ur
        orig_urlopen = ur.urlopen
        def fake_urlopen(req, timeout=None):
            raise ConnectionError('no network in unit test')
        ur.urlopen = fake_urlopen
        try:
            res = launcher.execute(cfg, self.state, launch=False, oci_module=fake)
        finally:
            ur.urlopen = orig_urlopen
        self.assertEqual(res, 'existing')
        self.assertTrue((self.state / 'success.txt').exists())
        self.assertFalse((self.state / 'notified.txt').exists(),
                          'failed Telegram delivery must not write the notified marker')

    def test_invalid_config_shape_fails_closed(self):
        cfg = self.full_cfg(self.state)
        cfg['shape'] = 'VM.Standard.E2.1.Micro'
        import json as _json
        cfile = Path(self.state) / 'cfg.json'
        cfile.write_text(_json.dumps(cfg))
        with self.assertRaises(ValueError):
            launcher.read_config(str(cfile))

    def test_missing_ssh_key_file_fails_closed(self):
        cfg = self.full_cfg(self.state)
        cfg['ssh_public_key_file'] = str(Path(self.state) / 'does-not-exist.pub')
        cfile = Path(self.state) / 'cfg.json'
        cfile.write_text(__import__('json').dumps(cfg))
        # FINDING (documented, no provisioning-logic change): read_config raises
        # raw FileNotFoundError for a missing key file (not the ValueError other
        # bad-field paths raise). It is still fail-closed (main() exits 1), but
        # the error type is inconsistent across the fail-closed validation paths.
        with self.assertRaises((ValueError, FileNotFoundError)):
            launcher.read_config(str(cfile))

    def test_invalid_ssh_key_format_fails_closed(self):
        cfg = self.full_cfg(self.state)
        bad = Path(self.state) / 'a1.pub'
        bad.write_text('not-a-key\n')
        cfg['ssh_public_key_file'] = str(bad)
        cfile = Path(self.state) / 'cfg.json'
        cfile.write_text(__import__('json').dumps(cfg))
        with self.assertRaises(ValueError):
            launcher.read_config(str(cfile))

    def test_pending_marker_permissions_are_restricted_on_posix(self):
        if os.name != 'posix':
            self.skipTest('mode checks are meaningful on POSIX only')
        cfg = self.full_cfg(self.state)
        fake = FakeOci(launch_result=self.ok_launch_result())
        launcher.execute(cfg, self.state, launch=True, oci_module=fake)
        self.assertEqual((self.state / 'pending.json').stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o700)


if __name__ == '__main__': unittest.main()
