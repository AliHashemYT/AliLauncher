"""Reader regressions use synthetic labels, never new console-run claims."""
from pathlib import Path
import copy,json,unittest
from evidence import evaluate,netty_record,strict
class Tests(unittest.TestCase):
 def test_native_netty_exact_types(self):
  row=dict(roundtrip=True,distinctChannelIds=True,enumeration='native_enumeration_returned',interfaces=2,addresses=2,syntheticInterfaces=False)
  self.assertTrue(netty_record(row));bad=copy.deepcopy(row);bad['enumeration']='SocketException_native_enumeration_unavailable';self.assertTrue(netty_record(bad))
  for key in row:
   bad=copy.deepcopy(row);bad.pop(key);self.assertFalse(netty_record(bad))
  for key,value in [('roundtrip',1),('distinctChannelIds',False),('interfaces',True),('addresses',-1),('syntheticInterfaces',True),('enumeration','pass')]:
   bad=copy.deepcopy(row);bad[key]=value;self.assertFalse(netty_record(bad))
 def test_preserved_real_failure_and_preflight_gate(self):
  root=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.70/run-20261022T051332088372Z');receipt=json.loads((root/'receipt.json').read_text())
  # Relabel a copy of existing raw evidence solely to exercise reader identity.
  raw={Path(x['path']).name.replace('v170','v171').replace('1.70','1.71'):Path(x['path']).read_bytes().replace(b'v170',b'v171').replace(b'1.70',b'1.71')for x in receipt['files']}
  delivery=dict(buildId=receipt['buildId']);run=receipt['runId'];name='v171-'+run+'-minecraft.log'
  before=evaluate(raw,delivery,run);self.assertFalse(before['nettyWorldChannelVerified']);self.assertFalse(before['worldAndPlayerObserved']);self.assertFalse(before['normalExitEvidence'])
  row=dict(roundtrip=True,distinctChannelIds=True,enumeration='SocketException_native_enumeration_unavailable',interfaces=0,addresses=0,syntheticInterfaces=False)
  line=('\nREAL_MINECRAFT_NETTY '+json.dumps(row)+'\n').encode();raw[name]+=line
  after=evaluate(raw,delivery,run);self.assertTrue(after['nettyWorldChannelVerified']);self.assertTrue(after['actualGameC1MethodObserved']);self.assertFalse(after['worldAndPlayerObserved']);self.assertFalse(after['normalExitEvidence'])
  for extra in [line,b'\nREAL_MINECRAFT_NETTY {"roundtrip":true,"roundtrip":true}\n',b'\nREAL_MINECRAFT_NETTY {"x":NaN}\n']:
   bad=copy.deepcopy(raw);bad[name]+=extra;r=evaluate(bad,delivery,run);self.assertFalse(r['worldAndPlayerObserved']);self.assertTrue(r['errors'])
 def test_strict_malformed_output(self):
  for text in ['{"x":1,"x":2}','{"x":Infinity}','{"x":NaN}']:
   with self.assertRaises(ValueError):strict(text)
if __name__=='__main__':unittest.main(verbosity=2)
