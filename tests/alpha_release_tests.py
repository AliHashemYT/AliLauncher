"""AliLauncher — created and maintained by AliHashemYT. Release evidence boundaries."""
from pathlib import Path
import hashlib, importlib.util, json, tempfile, unittest
ROOT=Path(__file__).resolve().parents[1]
def module(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
gate=module('alpha-gate');fetch=module('alpha-fetch');audit=module('alpha-audit')
class AlphaTests(unittest.TestCase):
    def test_default_is_blocked(self):
        candidate=json.loads((ROOT/'release/alpha-candidate.template.json').read_text())
        self.assertGreaterEqual(len(gate.validate(candidate,ROOT)),len(gate.REQUIRED))
    def candidate(self,base):
        # Synthetic evidence proves the validator's boundary checks only.
        file=base/'fixture-evidence.md';file.write_text('synthetic test, no physical result')
        c={'schema':1,'sourceCommit':'1'*40,'package':{'bytes':1,'sha256':'2'*64},'dependencyLockSha256':'3'*64,
           'freshConsole':dict(separatePhysicalTesterConsole=True,noPriorAliLauncherData=True,noReusedGameCache=True,testerOwnLegitimateAccount=True,firmware='11.00',model='base-ps4')}
        c['tests']={name:dict(result='passed',scope=scope,sourceCommit=c['sourceCommit'],packageSha256=c['package']['sha256'],dependencyLockSha256=c['dependencyLockSha256'],evidence=dict(path=file.name,sha256=gate.sha(file))) for name,scope in gate.REQUIRED.items()}
        return c
    def test_bind_all_tests_to_same_candidate(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);c=self.candidate(root);self.assertEqual(gate.validate(c,root),[])
            c['tests']['vanilla_189_world_controls_audio_save_reload']['packageSha256']='4'*64
            self.assertTrue(gate.validate(c,root))
    def test_pc_cannot_satisfy_physical(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);c=self.candidate(root);c['tests']['new_account_login_entitlement']['scope']='pc-clean-clone'
            self.assertTrue(gate.validate(c,root))
            c=self.candidate(root);c['freshConsole']['noReusedGameCache']=False;self.assertTrue(gate.validate(c,root))
    def test_missing_modified_and_escaped_evidence_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d)
            for path in ['../outside','missing.md','/absolute','folder\\outside']:
                c=self.candidate(root);c['tests']['official_download_resume_repair']['evidence']['path']=path
                self.assertTrue(gate.validate(c,root))
            c=self.candidate(root);(root/'fixture-evidence.md').write_text('changed');self.assertTrue(gate.validate(c,root))
    def test_fetch_cache_never_trusts_filename_alone(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);row=dict(id='fixture',filename='public-source.tar.gz',url='https://example.com/public-source.tar.gz',sha256=hashlib.sha256(b'expected').hexdigest(),license='MIT',licenseReview='synthetic fixture')
            with self.assertRaises(ValueError):fetch.fetch(row,root,offline=True)
            (root/row['filename']).write_bytes(b'corrupted')
            with self.assertRaises(ValueError):fetch.fetch(row,root,offline=True)
            (root/row['filename']).write_bytes(b'expected');self.assertEqual(fetch.fetch(row,root,offline=True).read_bytes(),b'expected')
            for url in ['http://example.com/a','https://'+'user'+':'+'pass'+'@example.com/a']:
                with self.assertRaises(ValueError):fetch.validate(dict(row,url=url))
    def test_package_path_escape_rejected(self):
        for path in ['/absolute','../escape','dir/../escape','dir\\escape','C:/drive','dir//file','']:
            self.assertFalse(audit.path_ok(path))
        self.assertTrue(audit.path_ok('runtime/fabric/loader.jar'))
    def test_source_fetch_requires_exact_public_revision(self):
        row=dict(id='fixture',url='https://github.com/example/fixture.git',commit='1'*40)
        with tempfile.TemporaryDirectory()as d:
            for replacement in [dict(commit='main'),dict(id='../outside'),dict(url='http://github.com/example/fixture.git'),dict(url='https://'+'user'+':'+'pass'+'@github.com/example/fixture.git')]:
                with self.assertRaises(ValueError):fetch.fetch_source(dict(row,**replacement),Path(d),offline=True)
            with self.assertRaises(ValueError):fetch.fetch_source(row,Path(d),offline=True)
if __name__=='__main__':unittest.main()
