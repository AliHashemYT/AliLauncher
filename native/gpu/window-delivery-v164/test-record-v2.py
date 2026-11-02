from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('receiver164',HERE/'record-v2.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def main():
 checks=0;delivery=dict(buildId='test-build',driverArchive=dict(sha256='a'*64),eglArchiveSetSha256='b'*64)
 identity=dict(schema=1,appVersion='1.64',probe='native-java-gpu-window-v164',buildId='test-build',runId='123',driverArchiveSha256='a'*64,eglArchiveSetSha256='b'*64,faultRecordAppVersion='1.64')
 m.identity(identity,delivery,'123');checks+=1
 for key in identity:
  for bad in(None,False,{},'wrong',123):
   r=dict(identity);r[key]=bad
   try:m.identity(r,delivery,'123')
   except(ValueError,TypeError):checks+=1
   else:raise AssertionError(('identity',key,bad))
 for n in('v164-1-trace.jsonl','v164-123-cpu-benchmarks.jsonl','v164-123-diagnostic-recovery.json'):assert m.PATTERN.fullmatch(n);checks+=1
 for n in('../v164-1-trace.jsonl','v163-1-trace.jsonl','v164-true-trace.jsonl','v164-1-secrets.json','v164-1-trace.jsonl/','v164-1-traceXjsonl','v164-'+('1'*21)+'-trace.jsonl'):assert not m.PATTERN.fullmatch(n);checks+=1
 good=dict(code=0,arithmeticResult=7,arithmeticBudgetExceeded=False,rawBitsChecks=[96,96],checksum=[9516446150656]*2,rawRoundtripNs=[100,20],directBufferPutFloatNs=[500,400],fastLeafEnabled=True,exceptionObserved=False,jitEnabled=False);assert m.benchmarks(good);checks+=1
 for key in good:
  for bad in(None,{},True,'bad'):
   if bad is good[key]:continue
   r=dict(good);r[key]=bad;assert not m.benchmarks(r),(key,bad);checks+=1
 assert m.benchmarks(dict(good,arithmeticResult=-1,arithmeticBudgetExceeded=True));checks+=1
 for data in(b'{"code":0,"code":1}',b'{"code":NaN}',b'{"code":Infinity}'):
  try:m.strict(data)
  except ValueError:checks+=1
  else:raise AssertionError('Malformed JSON accepted')
 files={'v164-123-trace.jsonl':(json.dumps(identity)+'\n').encode()};r=m.evaluate(files,delivery,'123');assert not r['normalMinecraftExitEvidence']and not r['nativeWorldAndPlayerObserved'];checks+=1
 recovery=dict(identity,status='deliberate_isolated_world_diagnostic_recovery',exitCode=124,reason=1);files['v164-123-diagnostic-recovery.json']=json.dumps(recovery).encode();r=m.evaluate(files,delivery,'123');assert r['deliberateIsolatedDiagnosticRecovery']and not r['normalMinecraftExitEvidence']and not r['nativeGameplayVerified'];checks+=1
 for bad in(True,0,125,'124'):
  files['v164-123-diagnostic-recovery.json']=json.dumps(dict(recovery,exitCode=bad)).encode()
  try:m.evaluate(files,delivery,'123')
  except ValueError:checks+=1
  else:raise AssertionError('Invalid recovery accepted')
 class FTP:
  def __init__(self,answers):self.answers=answers
  def sendcmd(self,command):return self.answers[command.split('/v164-',1)[1].split('-trace',1)[0]]
 assert m.select_run(None,{'1'},None)=='1';checks+=1
 assert m.select_run(None,{'1','2'},'1')=='1';checks+=1
 assert m.select_run(FTP({'1':'213 20261021200000','2':'213 20261021190000'}),{'1','2'},None)=='1';checks+=1
 for answers in({'1':'bad','2':'bad'},{'1':'213 20261021200000','2':'213 20261021200000'},{'1':'213 20261321200000','2':'213 20261021200000'}):
  try:m.select_run(FTP(answers),{'1','2'},None)
  except ValueError:checks+=1
  else:raise AssertionError('Untrusted latest run accepted')
 target=ROOT/'artifacts/minecraft-console-reader-reference-1.64-v2.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='bounded_reader_identity_filenames_malformed_output_and_recovery_scope_checked',checks=checks,reader=m.binding(HERE/'record-v2.py'),test=m.binding(__file__),ftpOpened=False,nativeGameplayVerified=False),indent=2)+'\n');print(json.dumps(dict(report=str(target),checks=checks)))
if __name__=='__main__':main()
