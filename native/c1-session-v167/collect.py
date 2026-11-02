"""Bounded project-only FTP evidence collection; never infer success from exit."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import argparse,hashlib,json,re,time
from evidence import evaluate_bundle,strict_json_loads

ROOT=Path(__file__).resolve().parents[2]
LIMIT=8*1024*1024

def bind(p):
    p=Path(p).resolve()
    with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=digest)

class FetchFailure(Exception):
    def __init__(self,message,data):
        super().__init__(message);self.data=data

def decode_record(data,label,jsonl,errors):
    if data is None:
        errors.append('missing '+label);return [] if jsonl else {}
    try:
        text=data.decode('utf-8')
        if jsonl:
            result=[]
            for number,line in enumerate(text.splitlines(),1):
                if not line.strip():continue
                obj=strict_json_loads(line)
                if type(obj) is not dict:raise ValueError('line '+str(number)+' is not an object')
                result.append(obj)
            return result
        obj=strict_json_loads(text)
        if type(obj) is not dict:raise ValueError('not an object')
        return obj
    except (UnicodeError,ValueError,TypeError) as e:
        errors.append(label+': '+str(e));return [] if jsonl else {}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run');args=parser.parse_args()
    if args.run and not re.fullmatch('[0-9]+',args.run):parser.error('--run must contain decimal digits only')
    deliveryPath=ROOT/'artifacts/c1-standalone-delivery-1.67-v1.json'
    delivery=strict_json_loads(deliveryPath.read_text(encoding='utf-8'))
    assert delivery.get('transferVerified') is True,'Validated package delivery required'
    assert delivery['package']['sha256']==delivery['packageReadback']['sha256']
    assert delivery.get('appVersion')=='1.67'
    out=Path('D:/PS4-Java-Builds/c1-console-1.67')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    files=[];snapshots=[];errors=[];raw={};run=args.run;deadline=time.monotonic()+300
    try:
        with FTP(timeout=30) as ftp:
            ftp.connect('192.168.1.18',2121);ftp.login();ftp.voidcmd('TYPE I');ftp.cwd('/data/ps4java/gpu-probe')
            names=[Path(n).name for n in ftp.nlst()]
            if len(names)!=len(set(names)):raise ValueError('Duplicate FTP basenames')
            traces={re.fullmatch(r'v167-([0-9]+)-trace.jsonl',n).group(1):n for n in names if re.fullmatch(r'v167-([0-9]+)-trace.jsonl',n)}
            if not traces:raise ValueError('No 1.67 run trace is available')
            if run:
                if run not in traces:raise ValueError('Requested 1.67 run trace missing')
            elif len(traces)==1:run=next(iter(traces))
            else:
                dates=[]
                for candidate,name in traces.items():
                    value=ftp.sendcmd('MDTM '+name)
                    if not re.fullmatch(r'213 [0-9]{14}',value):raise ValueError('Unusable trace modification time')
                    dates.append((datetime.strptime(value[4:],'%Y%m%d%H%M%S'),candidate))
                dates.sort()
                if dates[-1][0]==dates[-2][0]:raise ValueError('Ambiguous latest run; use --run')
                run=dates[-1][1]
            wanted=[n for n in names if n.startswith('v167-'+run+'-') or n=='v167-'+delivery['buildId']+'-'+run+'-class-load.log' or n=='hs_err_gpu1.67.log']
            def fetch(name):
                data=bytearray()
                def block(chunk):
                    if time.monotonic()>deadline:raise ValueError('Overall collection deadline')
                    remaining=LIMIT-len(data)
                    data.extend(chunk[:remaining])
                    if len(chunk)>remaining:raise ValueError('Per-file bound exceeded')
                try:ftp.retrbinary('RETR '+name,block,65536)
                except Exception as e:raise FetchFailure(type(e).__name__+': '+str(e),bytes(data)) from e
                return bytes(data)
            for name in sorted(wanted):
                if not re.fullmatch('[A-Za-z0-9_.-]+',name):raise ValueError('Unsafe remote filename')
                path=out/name
                try:first=fetch(name)
                except FetchFailure as e:
                    path.write_bytes(e.data);files.append(bind(path));snapshots.append(dict(name=name,complete=False,stable=False,error=str(e)));raise
                path.write_bytes(first);files.append(bind(path));raw[name]=first
                try:second=fetch(name)
                except FetchFailure as e:
                    secondPath=out/('second-read-'+name);secondPath.write_bytes(e.data);files.append(bind(secondPath));snapshots.append(dict(name=name,complete=False,stable=False,error=str(e)));raise
                stable=first==second;snapshots.append(dict(name=name,complete=True,stable=stable))
                if not stable:
                    secondPath=out/('second-read-'+name);secondPath.write_bytes(second);files.append(bind(secondPath));errors.append('Record changing: '+name)
    except Exception as e:errors.append('collection: '+type(e).__name__+': '+str(e))
    prefix='v167-'+str(run)
    def data(suffix):return raw.get(prefix+suffix)
    parsed=dict(
        codecache=decode_record(data('-codecache.json'),'codecache',False,errors),
        bootstrap=decode_record(data('-c1-bootstrap.json'),'bootstrap',False,errors),
        summary=decode_record(data('-summary.json'),'summary',False,errors),
        validation=decode_record(data('-c1-validation.jsonl'),'validation',True,errors),
        trace=decode_record(data('-trace.jsonl'),'trace',True,errors))
    expected=dict(appVersion='1.67',buildId=delivery['buildId'],runId=str(run))
    bundle=dict(**parsed,expectedIdentity=expected,collectionErrors=errors,stableReads=bool(snapshots) and all(x['complete'] and x['stable'] for x in snapshots),faultFilePresent=data('-fault.json') is not None,faultBytes=len(data('-fault.json') or b''),fatalBytes=len(raw.get('hs_err_gpu1.67.log',b'')),vmOutputFilePresent=data('-vm-output.log') is not None,vmOutputBytes=len(data('-vm-output.log') or b''))
    verdict=evaluate_bundle(bundle)
    result=dict(schema=1,status='expanded_c1_console_bytes_preserved_and_evaluated',appVersion='1.67',buildId=delivery['buildId'],runId=run,packageSha256=delivery['package']['sha256'],delivery=bind(deliveryPath),receiver=bind(__file__),predicate=bind(Path(__file__).with_name('evidence.py')),files=files,snapshots=snapshots,**parsed,verdict=verdict,collectionErrors=errors,gameplayVerified=False,gamePerformanceMeasured=False,zeroComparisonClaimed=False,scope='All project-run extras are preserved. Partial, malformed, changing, mismatched or incomplete records remain failures; inherited unrun GPU fields are ignored. Comparison is within one x86/C1 VM, not Zero or Minecraft FPS.')
    report=out/'receipt.json';report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=str(report),runId=run,expandedSuiteVerified=verdict['suiteVerified'],errors=verdict['errors'])))

if __name__=='__main__':main()
