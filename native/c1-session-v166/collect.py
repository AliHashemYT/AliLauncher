"""Bounded read-only collection of C1 1.66; no gameplay claims inferred."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP,error_perm
import argparse,hashlib,json,re
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--run');args=ap.parse_args()
 deliveryPath=ROOT/'artifacts/c1-standalone-delivery-1.66-v1.json';delivery=json.loads(deliveryPath.read_text(encoding='utf-8'));assert delivery['transferVerified'] and delivery['package']['sha256']==delivery['packageReadback']['sha256']
 out=Path('D:/PS4-Java-Builds/c1-console-1.66')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);files=[]
 with FTP(timeout=30) as ftp:
  ftp.connect('192.168.1.18',2121);ftp.login();ftp.voidcmd('TYPE I');ftp.cwd('/data/ps4java/gpu-probe');names=[Path(n).name for n in ftp.nlst()]
  traces={re.fullmatch(r'v166-([0-9]+)-trace.jsonl',n).group(1):n for n in names if re.fullmatch(r'v166-([0-9]+)-trace.jsonl',n)};assert traces,'No C1 run trace'
  if args.run:assert args.run in traces;run=args.run
  elif len(traces)==1:run=next(iter(traces))
  else:
   dates=[]
   for run,name in traces.items():
    value=ftp.sendcmd('MDTM '+name);assert re.fullmatch(r'213 [0-9]{14}',value);date=datetime.strptime(value[4:],'%Y%m%d%H%M%S');dates.append((date,run))
   dates.sort();assert dates[-1][0]!=dates[-2][0],'Ambiguous latest run';run=dates[-1][1]
  wanted=[n for n in names if n.startswith('v166-'+run+'-') or n=='v166-'+delivery['buildId']+'-'+run+'-class-load.log' or n=='hs_err_gpu1.66.log']
  def fetch(name):
   data=bytearray()
   def block(b):
    data.extend(b)
    if len(data)>8*1024*1024:raise ValueError('Record too large')
   ftp.retrbinary('RETR '+name,block,65536);return bytes(data)
  for name in sorted(wanted):
   a=fetch(name);path=out/name;path.write_bytes(a);b=fetch(name);assert a==b,'Record changing; preserved snapshot, retry after test finishes';files.append(bind(path))
 def text(suffix):
  found=[r for r in files if r['path'].endswith(suffix)];return Path(found[0]['path']).read_text(encoding='utf-8') if len(found)==1 else ''
 trace=[json.loads(l) for l in text('-trace.jsonl').splitlines()];assert trace and trace[0]['appVersion']=='1.66' and trace[0]['buildId']==delivery['buildId'] and str(trace[0]['runId'])==run,'Mixed trace identity'
 summary=json.loads(text('-summary.json') or '{}');cache=json.loads(text('-codecache.json') or '{}');boot=json.loads(text('-c1-bootstrap.json') or '{}');validation=[json.loads(l) for l in text('-c1-validation.jsonl').splitlines()]
 for obj in [summary,cache,boot]+validation[:1]:
  if obj:assert obj.get('buildId')==delivery['buildId'] and str(obj.get('runId'))==run and obj.get('appVersion')=='1.66','Mixed C1 identity'
 actual=next((x for x in validation if x.get('probe')=='actual_HotSpot_C1_Java_method'),{});timing=next((x for x in validation if x.get('probe')=='C1_integer_timing'),{})
 compiled=bool(cache.get('code')==0 and actual.get('code')==0 and actual.get('result')==7 and actual.get('exception') is False and timing.get('nativeMethodStatus')==31 and timing.get('checks')==144 and timing.get('checksum')==-42015391744 and type(timing.get('elapsedNs')) is int and timing['elapsedNs']>0)
 result=dict(schema=1,status='c1_console_bytes_preserved_and_evaluated',delivery=bind(deliveryPath),receiver=bind(__file__),buildId=delivery['buildId'],runId=run,packageSha256=delivery['package']['sha256'],files=files,summary=summary,codecache=cache,bootstrap=boot,validation=validation,actualCompiledJavaIntegerMethodVerified=compiled,workerJoined=summary.get('workerJoined') is True,normalGameExitClaimed=False,gameplayVerified=False,gamePerformanceMeasured=False,scope='Legacy GPU/Zero summary fields describe unrun tests and are not interpreted as results. Compiled success requires the dedicated C1 nmethod/checksum/timing record. Failure and missing records remain explicit.')
 report=out/'receipt.json';report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(report),runId=run,compiledJavaVerified=compiled,codecacheCode=cache.get('code'),summaryCode=summary.get('code'))))
if __name__=='__main__':main()
