import io,json,struct,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from wearlab.data import split_ranks,clean_cycle,prepare
from wearlab.models import mechanics_features,calibrated_threshold,first_sustained,Models
from wearlab.study import group_scores,metrics,wilson
from wearlab.audit import grouped,audit_task,verify_baseline
from wearlab.acquire import RawArchive

# I check the scoring rules with fixtures small enough to work through by hand.
# Tiny fixtures make it harder for a big dataset to hide a bad split.
class ProtocolTests(unittest.TestCase):
    def test_operation_audit_recomputes_median_and_target_threshold(self):
        scores = {}
        for operation, offset in [('source', 0), ('a', 0), ('b', 10)]:
            values = {rank: float(rank + offset) for rank in range(200)}
            scores[('source', operation, 'm')] = {'total': 200, 'values': values}
        np.testing.assert_array_equal(grouped(scores, 'source', ['a', 'b'], 'm', 'healthy'),
                                      np.arange(40, 70) + 5)
        rows = audit_task(scores, {'train': ['source'], 'test': ['a', 'b']}, 'm', .05)
        full = next(row for row in rows if row['omitted_operation'] == 'none' and row['calibration'] == 'early_target')
        without_b = next(row for row in rows if row['omitted_operation'] == 'b' and row['calibration'] == 'early_target')
        self.assertEqual((full['threshold'], without_b['threshold']), (44, 39))
        self.assertEqual((full['healthy_n'], without_b['healthy_n']), (30, 30))
        scores[('source', 'a', 'm')]['values'].pop(40)
        with self.assertRaises(ValueError):grouped(scores, 'source', ['a', 'b'], 'm', 'healthy')

    def test_operation_audit_rejects_mismatch_with_saved_benchmark(self):
        scores = {('s', op, 'm'): {'total': 200, 'values': {rank: float(rank) for rank in range(200)}}
                  for op in ['s', 'a']}
        task = {'name': 'synthetic', 'train': ['s'], 'test': ['a'],
                'methods': {'m': {'false_alarms': 999, 'detected': 50, 'auroc': 1,
                                  'threshold': 39, 'target_calibrated': {'false_alarms': 30, 'detected': 50, 'threshold': 39}}}}
        rows = audit_task(scores, task, 'm', .05)
        with self.assertRaisesRegex(ValueError, 'do not reproduce'):
            verify_baseline(rows, task, 'm')

    def test_chronological_splits_are_disjoint(self):
        s=split_ranks(200)
        self.assertEqual([len(s[k]) for k in s],[20,20,30,50])
        for a in s:
            for b in s:
                if a!=b:self.assertFalse(s[a]&s[b])
        self.assertNotIn(100,set.union(*s.values()))
    def test_torque_cannot_leak_into_prediction_features(self):
        a=np.random.default_rng(3).normal(size=(100,24));b=a.copy();b[:,18:]=99999
        np.testing.assert_array_equal(mechanics_features(a),mechanics_features(b))
    def test_calibration_is_finite_sample_order_statistic(self):
        self.assertEqual(calibrated_threshold(np.arange(20),.05),19)
        self.assertEqual(calibrated_threshold(np.arange(20),.1),18)
        with self.assertRaises(ValueError):calibrated_threshold(np.arange(20),.01)
    def test_alarm_ignores_fit_period_and_resets_across_gaps(self):
        self.assertIsNone(first_sustained([0,1,2,3,4],[2]*5,1))
        self.assertIsNone(first_sustained([70,71,73,74,75],[2]*5,1))
        self.assertEqual(first_sustained(range(70,76),[0,2,2,2,2,2],1),dict(start_rank=71,confirmed_rank=75))
    def test_groups_use_only_requested_split(self):
        d={'total':200,'ranks':list(range(200)),'scores':{'m':list(range(200))}}
        np.testing.assert_array_equal(group_scores({'a':d},['a'],'healthy','m'),np.arange(40,70))
        np.testing.assert_array_equal(group_scores({'a':d},['a'],'faulty','m'),np.arange(150,200))
    def test_target_calibration_changes_threshold_without_test_leakage(self):
        def operation(offset):
            values=np.zeros(200)
            values[20:40]=np.arange(20)+offset
            values[40:70]=1e6
            values[150:]=2e6
            return {'total':200,'ranks':list(range(200)),'scores':{'m':values.tolist()}}
        scored={'source':operation(0),'target':operation(100)}
        source=calibrated_threshold(group_scores(scored,['source'],'calibration','m'),.05)
        target=calibrated_threshold(group_scores(scored,['target'],'calibration','m'),.05)
        self.assertEqual((source,target),(19,119))
        scored['target']['scores']['m'][40:70]=[-1e9]*30
        self.assertEqual(calibrated_threshold(group_scores(scored,['target'],'calibration','m'),.05),target)
    def test_missing_evaluation_cycle_blocks_benchmark(self):
        d={'total':200,'ranks':[r for r in range(200) if r!=40],'scores':{'m':[r for r in range(200) if r!=40]}}
        with self.assertRaises(ValueError):group_scores({'a':d},['a'],'healthy','m')
    def test_perfect_detection_still_has_nonzero_uncertainty(self):
        m=metrics(np.zeros(30),np.ones(50)*2,1)
        self.assertEqual(m['auroc'],1);self.assertEqual(m['false_alarms'],0)
        self.assertGreater(m['false_alarm_interval'][1],.1)
        self.assertLess(m['detection_interval'][0],1)

class SignalTests(unittest.TestCase):
    def test_raw_extra_columns_ignored_and_torque_signs_applied(self):
        a=np.zeros((300,36));a[:,18:24]=1;a[:,24:]=1e9
        f=io.StringIO();np.savetxt(f,a,delimiter=',')
        samples,t,s,q=clean_cycle(f.getvalue().encode())
        self.assertEqual(samples.shape,(128,24))
        np.testing.assert_allclose(samples[:,18:24],np.tile([-1,-1,1,1,-1,-1],(128,1)),atol=1e-5)
        self.assertTrue(np.all(np.diff(t)>0));self.assertEqual(q['retained_samples'],250)
    def test_truncated_cycle_is_rejected(self):
        f=io.StringIO();np.savetxt(f,np.zeros((40,24)),delimiter=',')
        with self.assertRaises(ValueError):clean_cycle(f.getvalue().encode())
    def test_torque_shift_is_visible_to_residual_monitor(self):
        rng=np.random.default_rng(2);x=rng.normal(size=(24,128,24))
        x[:,:,18:24]=.5*x[:,:,12:18]+np.sin(x[:,:,:6])+.1*rng.normal(size=(24,128,6))
        summary=rng.normal(size=(24,36));model=Models().fit(x,summary)
        healthy=model.score(x,summary)[0]['residual']
        bad=x.copy();bad[:,:,20]+=4
        faulty=model.score(bad,summary)[0]['residual']
        self.assertGreater(np.median(faulty),10*np.median(healthy))

class ArchiveTests(unittest.TestCase):
    def test_prepared_cache_works_without_raw_download(self):
        class MissingRaw:
            groups={'1050':[]}
            def available(self,op):return False
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'cache').mkdir()
            (root/'cache/1050.npz').write_bytes(b'cached')
            (root/'cache/1050.json').write_text(json.dumps(dict(version=1,operation='1050',total=1,accepted=1,source_crc_verified=True)))
            with patch('wearlab.data.ROOT',root),patch('wearlab.data.ensure_dirs'),patch('wearlab.data.RawArchive',return_value=MissingRaw()):
                self.assertEqual(len(prepare()['operations']),1)
                (root/'cache/1050.npz').unlink()
                with self.assertRaisesRegex(FileNotFoundError,'Download the data first'):prepare()

    def test_crc_validation_rejects_modified_member(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'metadata').mkdir();(root/'downloads/raw_ranges').mkdir(parents=True)
            name='ME-AD/CSV/3000_CSV/a.csv';payload=b'0,1,2\n'*100;buffer=io.BytesIO()
            with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr(name,payload)
            binary=buffer.getvalue()
            with zipfile.ZipFile(io.BytesIO(binary)) as z:info=z.infolist()[0]
            index=[dict(name=name,size=len(payload),compressed=info.compress_size,offset=0)]
            (root/'metadata/archive_index.json').write_text(json.dumps(index))
            plan=[dict(operation='3000',start=0,end=len(binary)-1,file='part.bin')]
            (root/'metadata/range_plan.json').write_text(json.dumps(plan))
            file=root/'downloads/raw_ranges/part.bin';file.write_bytes(binary)
            with patch('wearlab.acquire.ROOT',root):
                a=RawArchive();self.assertEqual(a.read(a.groups['3000'][0]),payload)
                bad=bytearray(binary);bad[14:18]=b'\x00\x00\x00\x00';file.write_bytes(bad)
                a=RawArchive()
                with self.assertRaisesRegex(ValueError,'CRC mismatch'):a.read(a.groups['3000'][0])

if __name__=='__main__':unittest.main()
