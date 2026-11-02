"""AliLauncher — created and maintained by AliHashemYT. Immutable input integrity."""
from pathlib import Path
import importlib.util,tempfile,unittest,json
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('contract',ROOT/'scripts/alpha-input-contract.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
PATHS=json.loads((ROOT/'native/alpha/bridge/preflight-paths.json').read_text(encoding='utf8'))['paths']
class ContractTests(unittest.TestCase):
    def stage(self,root):
        for name in PATHS:
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'synthetic immutable input')
    def test_rebuilt_bridge_changes_contract_and_stale_header_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);self.stage(root);old=m.render(m.collect(root,PATHS));m.verify(root,PATHS,old)
            p=root/'runtime/ps4-real-minecraft-launch.jar';p.write_bytes(b'new source-built bridge fixture')
            with self.assertRaises(ValueError):m.verify(root,PATHS,old)
            new=m.render(m.collect(root,PATHS));self.assertNotEqual(old,new);m.verify(root,PATHS,new)
    def test_missing_unsafe_duplicate_inputs_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            root=Path(d);self.stage(root)
            for paths in [PATHS[:-1],PATHS[:-1]+[PATHS[0]],['runtime/../outside']+PATHS[1:]]:
                with self.assertRaises(ValueError):m.collect(root,paths)
            (root/PATHS[0]).unlink()
            with self.assertRaises(ValueError):m.collect(root,PATHS)
    def test_source_manifest_forbids_drive_and_escape_paths(self):
        spec=importlib.util.spec_from_file_location('bridge',ROOT/'native/alpha/build_bridge.py');bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)
        for path in ['/absolute.java','C:/local.java','native/../../outside.java','native\\local.java']:
            with self.assertRaises(ValueError):bridge.source(path)
if __name__=='__main__':unittest.main()
