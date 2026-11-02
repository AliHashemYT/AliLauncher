"""Negative evidence fixtures for the additional input block, no console receipt."""
import importlib.util,json,hashlib,copy
from pathlib import Path
HERE=Path(__file__).parent;ROOT=HERE.parents[2]
p=HERE/'input_receipt.py';spec=importlib.util.spec_from_file_location('input_receipt_test',p);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 checks=0
 sample={k:0 for k in r.INTEGERS};sample.update({k:False for k in r.BOOLEANS});sample.update(configured=True,attempted=True,starts=2,stops=2,**{k:2 for k in ('padOpened','padClosed','keyboardOpened','keyboardClosed','mouseOpened','mouseClosed','keyboardReads','mouseReads','padReads')},**{k:-1 for k in ('padHandle','keyboardHandle','mouseHandle')})
 def rejects(value):
  nonlocal checks
  try:r.summary(value)
  except ValueError:checks+=1;return
  raise AssertionError('Malformed input block accepted')
 for k in r.BOOLEANS|r.INTEGERS:
  x=copy.deepcopy(sample);del x[k];rejects(dict(workerJoined=True,gpuInput=x))
  for bad in ([0,'false',None] if k in r.BOOLEANS else [False,'0',0.0,None,2**31]):
   x=copy.deepcopy(sample);x[k]=bad;rejects(dict(workerJoined=True,gpuInput=x))
 for bad in [None,[],{},False]:rejects(dict(workerJoined=True,gpuInput=bad))
 rejects(dict(workerJoined=False,gpuInput=sample))
 for k in r.BOOLEANS|r.INTEGERS:
  x=copy.deepcopy(sample);x[k]=not x[k] if k in r.BOOLEANS else x[k]+1
  if k.endswith('Reads'):x[k]=0
  assert not r.verified(x),k;checks+=1
 # These are incomplete input-only sequences and cannot establish a console run.
 for ops in [[],[dict(operation='gpu-input-configured',stage=0,code=1)],[dict(operation='gpu-input-configured',stage=0,code=0)]]:
  try:r.validate_success(dict(workerJoined=True,gpuInput=sample),ops)
  except ValueError:checks+=1;continue
  raise AssertionError('Incomplete lifecycle accepted')
 report=dict(schema=1,status='passed_negative_gpu_input_receipt_reference',checks=checks,validator=binding(p),inputs=[binding(__file__),binding(p)],consoleTested=False,nativePlay=False,fullHardwareReceiptConstructed=False,realFtpUsed=False)
 out=ROOT/'artifacts/gpu-input-receipt-reference-1.24.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],checks=checks)))
if __name__=='__main__':main()
