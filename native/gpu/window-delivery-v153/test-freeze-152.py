"""Exercise immutable preservation reuse with isolated supplied local records."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,types
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('freeze_candidate',HERE/'freeze_152.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
def binding(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def require(v,s):
 if not v:raise ValueError(s)
def main():
 out=Path('D:/PS4-Java-Builds/gpu-freeze-reference-1.53-ancestor152')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 fake=out/'supplied-project';(fake/'artifacts').mkdir(parents=True);f.ROOT=fake
 original=out/'original.txt';original.write_text('immutable baseline\n');initial=original.read_bytes();copy=out/'old-copy.txt';copy.write_bytes(initial);new=out/'new.txt';new.write_text('new input\n')
 row=binding(original);index=out/'prior-index.json';index.write_text(json.dumps(dict(files=[dict(originalPath=str(original),preservedPath=str(copy),bytes=row['bytes'],sha256=row['sha256'])])))
 delivery=fake/'artifacts/gpu-window-delivery-1.52.json'
 delivery.write_text(json.dumps(dict(appVersion='1.52',transferVerified=True,preservationIndex=binding(index))))
 b=types.SimpleNamespace(read=lambda p:json.loads(Path(p).read_text()),require=require,binding=binding,digest=lambda p:binding(p)['sha256'],utc=lambda:'reference-only',PACKAGE_SHA='a'*64,REPORT_SHA='b'*64)
 report=dict(sourceProvenanceStatus='reference-only',historicalInputDivergences=[])
 refs=[]
 def run(name):
  directory=out/name;directory.mkdir();return f.freeze(directory,report,{original:binding(original),new:binding(new)},b)
 kept,index_path=run('valid-reuse');refs.append(binding(index_path));assert kept['reusedPreviouslyFrozenFiles']==1
 item=next(x for x in kept['files'] if x['originalPath']==str(original));assert item['preservedPath']==str(copy) and copy.read_bytes()==initial
 original.write_text('changed original\n');fresh,_=run('new-digest-requires-copy');assert fresh['reusedPreviouslyFrozenFiles']==0 and copy.read_bytes()==initial
 original.write_text('immutable baseline\n');copy.write_text('tampered\n')
 try:run('tampered-prior-copy')
 except ValueError as e:assert str(e)=='Changed reusable frozen input'
 else:raise AssertionError('Tampered ancestor accepted')
 copy.write_bytes(original.read_bytes());prior=json.loads(index.read_text());prior['files'].append(prior['files'][0]);index.write_text(json.dumps(prior));delivery.write_text(json.dumps(dict(appVersion='1.52',transferVerified=True,preservationIndex=binding(index))))
 try:run('duplicate-ancestor')
 except ValueError as e:assert str(e)=='Duplicate preservation ancestor original'
 else:raise AssertionError('Duplicate ancestor accepted')
 prior['files']=prior['files'][:1];index.write_text(json.dumps(prior))
 try:run('changed-ancestor-index')
 except ValueError as e:assert str(e)=='Changed preservation ancestor index'
 else:raise AssertionError('Changed ancestor index accepted')
 result=dict(schema=1,status='passed_immutable_preservation_reuse_reference',checks=5,reusedCopyRehashed=True,changedSourceCopiedSeparately=True,tamperedCopyRejected=True,duplicateOriginalRejected=True,changedIndexRejected=True,suppliedLocalRecordsOnly=True,fullHardwareReceiptConstructed=False,realFtpUsed=False,consoleTested=False,nativePlay=False,inputs=[binding(Path(__file__)),binding(HERE/'freeze_152.py')],referenceOutputs=refs)
 target=ROOT/'artifacts/gpu-freeze-reference-1.53-ancestor152.json';target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=result['checks'],report=str(target))))
if __name__=='__main__':main()
