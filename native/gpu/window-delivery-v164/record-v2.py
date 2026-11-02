"""Read only one hash-bound project run. Recovery/return-home is not gameplay."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import argparse,hashlib,importlib.util,json,re,time
ROOT=Path(__file__).resolve().parents[3];REMOTE='/data/ps4java/gpu-probe';CAP=8*1024*1024
spec=importlib.util.spec_from_file_location('actual163_typed_evidence',ROOT/'native/gpu/window-delivery-v163/record.py');previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
binding,strict=previous.binding,previous.strict
SUFFIXES=('trace.jsonl','summary.json','fault.json','driver.log','minecraft-exit.json','pregame.json','minecraft.log','memory.jsonl','telemetry.jsonl','cpu-benchmarks.jsonl','diagnostic-recovery.json')
PATTERN=re.compile(r'v164-([0-9]{1,20})-('+ '|'.join(re.escape(s)for s in SUFFIXES)+')')
def identity(value,delivery,run):
 expected=dict(schema=1,appVersion='1.64',probe='native-java-gpu-window-v164',buildId=delivery['buildId'],runId=run,driverArchiveSha256=delivery['driverArchive']['sha256'],eglArchiveSetSha256=delivery['eglArchiveSetSha256'],faultRecordAppVersion='1.64')
 if type(value)is not dict:raise ValueError('Missing identity object')
 for key,want in expected.items():
  if value.get(key)!=want or type(value[key])is not type(want):raise ValueError('Run identity mismatch '+key)
def benchmarks(value):
 if type(value)is not dict:return False
 integer=lambda x:type(x)is int
 return type(value.get('code'))is int and value['code']==0 and integer(value.get('arithmeticResult'))and value['arithmeticResult']in(7,-1)and value.get('arithmeticBudgetExceeded')is(value['arithmeticResult']==-1)and value.get('rawBitsChecks')==[96,96]and all(integer(x)for x in value['rawBitsChecks'])and value.get('checksum')==[9516446150656,9516446150656]and all(integer(x)for x in value['checksum'])and all(type(value.get(k))is list and len(value[k])==2 and all(integer(x)and x>0 for x in value[k])for k in('rawRoundtripNs','directBufferPutFloatNs'))and value.get('fastLeafEnabled')is True and value.get('exceptionObserved')is False and value.get('jitEnabled')is False
def evaluate(files,delivery,run):
 prefix='v164-'+run;trace=files.get(prefix+'-trace.jsonl',b'').splitlines()
 if not trace:raise ValueError('Missing run trace')
 identity(strict(trace[0]),delivery,run);events=[strict(line)for line in trace[1:]]
 jsons={};jsonlines={}
 for suffix in('pregame.json','summary.json','minecraft-exit.json','diagnostic-recovery.json'):
  data=files.get(prefix+'-'+suffix)
  if data is None:continue
  value=strict(data);identity(value,delivery,run);jsons[suffix]=value
 for suffix in('memory.jsonl','telemetry.jsonl'):
  jsonlines[suffix]=[strict(line)for line in files.get(prefix+'-'+suffix,b'').splitlines()]
 log=files.get(prefix+'-minecraft.log',b'').decode('utf-8',errors='replace')
 records=[]
 for name,value in jsons.items():
  session=value.get('interactiveSession',{});game=value.get('minecraftStartup',{})
  world=(type(session)is dict and session.get('worldAndPlayerObserved')is True and 'REAL_MINECRAFT actual_client_world_and_player_present'in log)
  recovery=name=='diagnostic-recovery.json'
  if recovery and(value.get('status')!='deliberate_isolated_world_diagnostic_recovery'or type(value.get('exitCode'))is not int or value['exitCode']!=124 or type(value.get('reason'))is not int or value['reason']not in(1,2)):raise ValueError('Malformed isolated recovery record')
  final=events[-1]if events else None
  normal=(name=='minecraft-exit.json'and value.get('status')=='actual_jvm_exit_hook'and type(value.get('requestedExitCode'))is int and value['requestedExitCode']==0 and type(game)is dict and game.get('vmExitHookCalled')is True and type(game.get('vmExitCode'))is int and game['vmExitCode']==0 and final==dict(operation='shell-exit-request',stage=6,code=0)and 'Stopping!'in log)
  records.append(dict(record=name,priorWorkloadVerified=previous.previous_groups_verified(value),socketVerified=previous.socket_verified(value.get('javaSocket')),durabilityVerified=previous.durability_verified(value.get('javaDurability')),worldIoVerified=previous.world_io_verified(value.get('javaWorldIo')),cpuBenchmarksVerified=benchmarks(value.get('cpuBenchmarks')),nativeWorldAndPlayerObserved=world,normalMinecraftExitEvidence=normal,deliberateIsolatedDiagnosticRecovery=recovery,nativeGameplayVerified=False,actual=value))
 fatal=files.get('hs_err_gpu1.64.log',b'').decode('utf-8',errors='replace');fatal_associated='v164-'+delivery['buildId']+'-'+run+'-class-load.log'in fatal
 return dict(runId=run,status='bound_run_evidence_preserved_not_gameplay_certification',associatedFatalError=fatal_associated,fatalHead=fatal.splitlines()[:40]if fatal_associated else [],records=records,events=events,memory=jsonlines['memory.jsonl'],telemetry=jsonlines['telemetry.jsonl'],titleLogged='REAL_MINECRAFT actual_title_first_seen_no_loading_overlay'in log,worldLoadingLogged='REAL_MINECRAFT actual_screen_eub'in log,nativeWorldAndPlayerObserved=any(r['nativeWorldAndPlayerObserved']for r in records),normalMinecraftExitEvidence=any(r['normalMinecraftExitEvidence']for r in records),deliberateIsolatedDiagnosticRecovery=any(r['deliberateIsolatedDiagnosticRecovery']for r in records),faultFilePresent=prefix+'-fault.json'in files,faultFileBytes=len(files.get(prefix+'-fault.json',b'')),gameLogTail=log.splitlines()[-100:],nativeGameplayVerified=False,hotspotJitEnabled=False)
def select_run(ftp,runs,explicit):
 if explicit:
  if explicit not in runs:raise ValueError('Requested run missing')
  return explicit
 if len(runs)==1:return next(iter(runs))
 if not runs:raise ValueError('No164run')
 stamps={}
 for run in runs:
  try:answer=ftp.sendcmd('MDTM '+REMOTE+'/v164-'+run+'-trace.jsonl')
  except Exception as problem:raise ValueError('Multiple runs and no trustworthy MDTM; supply --run')from problem
  match=re.fullmatch(r'213 ([0-9]{14})(?:[.][0-9]+)?',answer)
  if not match:raise ValueError('Untrusted MDTM; supply --run')
  datetime.strptime(match[1],'%Y%m%d%H%M%S');stamps[run]=match[1]
 latest=max(stamps.values());choices=[run for run,stamp in stamps.items()if stamp==latest]
 if len(choices)!=1:raise ValueError('Ambiguous run timestamps; supply --run')
 return choices[0]
def main():
 p=argparse.ArgumentParser();p.add_argument('--host',default='192.168.1.18');p.add_argument('--port',type=int,default=2121);p.add_argument('--run');p.add_argument('--user-saw-world',action='store_true');p.add_argument('--normal-exit-confirmed',action='store_true');args=p.parse_args()
 deliverypath=ROOT/'artifacts/gpu-window-delivery-1.64.json';delivery=strict(deliverypath.read_bytes());assert delivery['appVersion']=='1.64'and delivery['transferVerified']is True
 out=Path('D:/PS4-Java-Builds/minecraft-console-1.64')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);files={};rows=[]
 with FTP(timeout=30)as ftp:
  ftp.connect(args.host,args.port);ftp.login();ftp.cwd(REMOTE);ftp.voidcmd('TYPE I');names=[Path(n).name for n in ftp.nlst()];assert len(names)<=4096 and len(names)==len(set(names))
  runs={m[1]for n in names if(m:=PATTERN.fullmatch(n))};run=select_run(ftp,runs,args.run)
  class_name='v164-'+delivery['buildId']+'-'+run+'-class-load.log';error_name='hs_err_gpu1.64.log'
  selected=[n for n in names if((m:=PATTERN.fullmatch(n))and m[1]==run)or n in(class_name,error_name)]
  for name in sorted(selected):
   copies=[]
   for attempt in range(2):
    size=ftp.size(name);limit=64*1024*1024 if name==class_name else CAP;assert type(size)is int and 0<=size<=limit;data=bytearray();deadline=time.monotonic()+60
    def append(chunk):
     if len(data)+len(chunk)>size or time.monotonic()>deadline:raise ValueError('Read cap/deadline')
     data.extend(chunk)
    ftp.retrbinary('RETR '+REMOTE+'/'+name,append,blocksize=65536);assert len(data)==size;copies.append(bytes(data))
   if copies[0]!=copies[1]:raise ValueError('Run is still changing; partial files preserved '+name)
   file=out/name;file.write_bytes(copies[0]);files[name]=copies[0];rows.append(binding(file))
 result=evaluate(files,delivery,run);receipt=dict(schema=1,status='project_console_records_preserved_and_evaluated',delivery=binding(deliverypath),packageSha256=delivery['package']['sha256'],buildId=delivery['buildId'],receiver=binding(__file__),files=rows,runs=[result],userSawWorld=args.user_saw_world,userConfirmedNormalReturn=args.normal_exit_confirmed,consoleTested=True,nativeGameplayVerified=False,nativePlay=False)
 report=out/'console-receipt.json';report.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(report=str(report),runId=run,worldObserved=result['nativeWorldAndPlayerObserved'],normalExit=result['normalMinecraftExitEvidence'],diagnosticRecovery=result['deliberateIsolatedDiagnosticRecovery'])),flush=True)
if __name__=='__main__':main()
