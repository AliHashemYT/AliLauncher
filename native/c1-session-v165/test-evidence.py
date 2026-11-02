from pathlib import Path
from copy import deepcopy
import hashlib,json,unittest
from evidence import compiled_method_verified
class EvidenceTests(unittest.TestCase):
 def setUp(self):
  self.cache=dict(code=0,protectCode=0,restoreCode=0,releaseCode=0,bytes=16777216,queryCodes=[0,0],observedModes=[7,7],canaries=True,containsQueriedPages=True,javaHeapExecutable=False)
  self.actual=dict(probe='actual_HotSpot_C1_Java_method',code=0,result=7,exception=False)
  self.timing=dict(probe='C1_integer_timing',nativeMethodStatus=31,checks=144,iterations=131072,repetitions=2,checksum=-42015391744,elapsedNs=100000)
 def test_valid_and_all_missing(self):
  self.assertTrue(compiled_method_verified(self.cache,self.actual,self.timing))
  for i,obj in enumerate((self.cache,self.actual,self.timing)):
   for key in obj:
    with self.subTest(object=i,key=key):
     rows=deepcopy([self.cache,self.actual,self.timing]);del rows[i][key];self.assertFalse(compiled_method_verified(*rows))
 def test_every_scalar_corruption(self):
  for i,obj in enumerate((self.cache,self.actual,self.timing)):
   for key,value in obj.items():
    for corrupt in [None,'0',{},[],False,True,0,1,-1,2**63]:
     if type(corrupt)==type(value) and corrupt==value:continue
     with self.subTest(object=i,key=key,bad=repr(corrupt)):
      rows=deepcopy([self.cache,self.actual,self.timing]);rows[i][key]=corrupt;self.assertFalse(compiled_method_verified(*rows))
 def test_typed_permission_array(self):
  for key in ['queryCodes','observedModes']:
   for value in [[False,False],[7],[0,0,0],[7,'7'],[0,7]]:
    cache=deepcopy(self.cache);cache[key]=value;self.assertFalse(compiled_method_verified(cache,self.actual,self.timing))
 def test_no_method_or_target_timing(self):
  for code in [0,1,3,15,30,32]:
   timing=deepcopy(self.timing);timing['nativeMethodStatus']=code;self.assertFalse(compiled_method_verified(self.cache,self.actual,timing))
  for elapsed in [0,-1,180_000_000_000,2**63]:
   timing=deepcopy(self.timing);timing['elapsedNs']=elapsed;self.assertFalse(compiled_method_verified(self.cache,self.actual,timing))
if __name__=='__main__':unittest.main()
