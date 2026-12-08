"""Windows publication races must not duplicate observer commands or API work."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/scripts'))
import adaptive_game as game
import recover_observer_publish as recovery


class BridgePublishTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup)
        self.bridge=game.ObserverBridge(Path(self.temp.name)/'bridge')

    def test_transient_locks_retry_same_payload_and_process_one_acknowledgement(self):
        original=game.os.replace;attempts=[];acks=[]
        def replace(source,target):
            attempts.append((str(source),str(target),Path(source).read_bytes()))
            if len(attempts)<4:raise PermissionError('fixture sharing lock')
            original(source,target)
        def response(identifier):
            acks.append(identifier)
            return dict(id=identifier,version=game.OBSERVER_VERSION,status='released')
        with patch.object(game.os,'replace',side_effect=replace),patch.object(game.time,'sleep') as sleep,patch.object(self.bridge,'response',side_effect=response):
            reply=self.bridge.command('release')
        self.assertEqual(len(attempts),4)
        self.assertEqual(len(set(attempts)),1)
        self.assertEqual(len(acks),1)
        self.assertEqual(sleep.call_count,3)
        saved=json.loads((self.bridge.directory/'request.json').read_text())
        self.assertEqual((saved['id'],saved['action']),(reply['id'],'release'))
        self.assertFalse(list(self.bridge.directory.glob('*.pending')))

    def test_permanent_lock_is_bounded_preserves_pending_and_does_not_poll_ack(self):
        with patch.object(game.os,'replace',side_effect=PermissionError('permanent lock')) as replace,patch.object(game.time,'sleep') as sleep,patch.object(self.bridge,'response') as response:
            with self.assertRaises(PermissionError):self.bridge.command('release')
        self.assertEqual(replace.call_count,game.BRIDGE_PUBLISH_ATTEMPTS)
        self.assertEqual(sleep.call_count,game.BRIDGE_PUBLISH_ATTEMPTS-1)
        response.assert_not_called()
        self.assertEqual(len(list(self.bridge.directory.glob('*.pending'))),1)

    def test_unrelated_io_error_is_not_retried(self):
        with patch.object(game.os,'replace',side_effect=FileNotFoundError('missing folder')) as replace,patch.object(game.time,'sleep') as sleep:
            with self.assertRaises(FileNotFoundError):self.bridge.command('release')
        replace.assert_called_once();sleep.assert_not_called()


class RecoveryProofTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.child=self.root/'child';self.observer=self.root/'observer'
        prepared=self.root/'candidate.bsg';prepared.write_bytes(b'fixture saved candidate')
        self.revision=dict(id='fixture',index=1,status='infrastructure_error',prepared_bsg=str(prepared),
            prepared_sha256=recovery.a.digest(prepared),
            error="in load\n    self.bridge.command('release')\n os.replace(.pending, request.json)\nPermissionError")

    def test_known_prepublication_failure_with_no_capture_is_recoverable(self):
        recovery.assert_unstarted(self.child,self.revision,self.observer)

    def test_any_local_or_observer_capture_blocks_reset(self):
        for owner in (self.child,self.observer):
            directory=owner/'captures/fixture';directory.mkdir(parents=True)
            capture=directory/'before.json';capture.write_text('{}')
            with self.assertRaisesRegex(ValueError,'Existing capture'):
                recovery.assert_unstarted(self.child,self.revision,self.observer)
            capture.unlink()

    def test_later_physics_stage_or_changed_candidate_blocks_reset(self):
        for key,value in (('capture_dir','recorded'),('physics_wall_seconds',0.0),('during_capture',{'images':[]})):
            with self.assertRaisesRegex(ValueError,'may have started'):
                recovery.assert_unstarted(self.child,dict(self.revision,**{key:value}),self.observer)
        with self.assertRaisesRegex(ValueError,'Prepared candidate changed'):
            recovery.assert_unstarted(self.child,dict(self.revision,prepared_sha256='0'*64),self.observer)
        with self.assertRaisesRegex(ValueError,'recognized initial'):
            recovery.assert_unstarted(self.child,dict(self.revision,error='later release timeout'),self.observer)

    def test_only_exact_bridge_patch_can_migrate_pins(self):
        bridge=Path(game.__file__).resolve()
        manifest=dict(source_hashes={},implementation_hashes={str(bridge):recovery.OLD_BRIDGE_SHA})
        digest = recovery.a.digest
        source = self.root / 'unrelated.py'
        source.write_text('original')
        manifest['implementation_hashes'][str(source)] = digest(source)

        # The recovery guard targets a historical exact hash. Exercise that
        # version even after a later change to the live adapter.
        def historical_digest(path):
            return recovery.NEW_BRIDGE_SHA if Path(path).resolve() == bridge else digest(path)

        with patch.object(recovery.a, 'digest', side_effect=historical_digest):
            recovery.check_pins(manifest, bridge)
            source.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'Unrelated pinned'):
                recovery.check_pins(manifest, bridge)
        with patch.object(recovery.a, 'digest', return_value='0' * 64):
            with self.assertRaisesRegex(ValueError, 'Unrecognized bridge migration'):
                recovery.check_pins(manifest, bridge)


if __name__=='__main__':unittest.main()
