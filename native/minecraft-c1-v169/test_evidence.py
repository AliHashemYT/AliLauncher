"""Pure receiver regression tests: synthetic fixtures are not console results."""
import unittest,json,copy
from pathlib import Path
from evidence import suite,game_sample,strict,ROOT

class EvidenceTests(unittest.TestCase):
    def fixture(self):
        p=Path('D:/PS4-Java-Builds/c1-console-1.68/run-20261022T032953593943Z/receipt.json');r=json.loads(p.read_text());rows=copy.deepcopy(r['validation']);rows[0]['appVersion']='1.69'
        return rows,dict(appVersion='1.69',buildId=r['buildId'],runId=r['runId'])
    def test_preserved_semantic_rules(self):
        rows,identity=self.fixture();self.assertTrue(suite(rows,identity)['suiteVerified'])
        for i in range(1,len(rows)):
            r=copy.deepcopy(rows);r.pop(i);self.assertFalse(suite(r,identity)['suiteVerified'])
    def test_gc_full_collection_cannot_mask_barrier(self):
        rows,identity=self.fixture();r=next(r for r in rows if r.get('probe')=='C1_gc_barrier');r['fullAfter']+=1
        self.assertFalse(suite(rows,identity)['suiteVerified'])
    def test_wrong_scope_and_bools_rejected(self):
        rows,identity=self.fixture();identity['appVersion']='1.68';self.assertFalse(suite(rows,identity)['suiteVerified'])
        rows,identity=self.fixture();rows[-1]['code']=False;self.assertFalse(suite(rows,identity)['suiteVerified'])
    def sample(self):
        return dict(source='actual_HotSpot_metadata',method='enn.f(Z)V',methodStatus=31,osrMethodStatus=1,osrEntryBci=-1,actualGameMethodCompiledByC1=True,nmethodCount=100,codeCacheCommittedBytes=4194304,codeCacheFreeBytes=60000000,codeCacheMaximumBytes=67108864,compilations=101,bailouts=0,osrCompilations=3,compilerStops=0,compilerAccumulatedMsApproximate=1000,countersAreApproximate=True)
    def test_actual_metadata_required(self):
        r=self.sample();self.assertTrue(game_sample(r));r.update(methodStatus=1,osrMethodStatus=31,osrEntryBci=29);self.assertTrue(game_sample(r))
        r['osrEntryBci']=-1;self.assertFalse(game_sample(r))
        for key in self.sample():
            r=self.sample();r.pop(key);self.assertFalse(game_sample(r),key)
        for key,value in [('methodStatus',True),('nmethodCount',False),('actualGameMethodCompiledByC1','true'),('codeCacheMaximumBytes',16777216),('method','enn.f()V')]:
            r=self.sample();r[key]=value;self.assertFalse(game_sample(r),key)
    def test_strict_json(self):
        for raw in ('{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}'):
            with self.assertRaises(ValueError):strict(raw)
if __name__=='__main__':unittest.main()
