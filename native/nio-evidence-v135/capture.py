"""Preserve two-read-stable project logs before the slower full provenance check."""
from datetime import datetime,timezone
from ftplib import FTP
from pathlib import Path
import hashlib,json,re,time
ROOT=Path(__file__).resolve().parents[2]
REMOTE='/data/ps4java/gpu-probe';CAP=2*1024*1024
def binding(p):
    p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    delivery=ROOT/'artifacts/gpu-window-delivery-1.35.json';d=json.loads(delivery.read_text())
    assert d['transferVerified'] and d['appVersion']=='1.35'
    out=Path('D:/PS4-Java-Builds/gpu-window-console-1.35-preflight')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    runs={};files=[]
    with FTP(timeout=10) as ftp:
        ftp.connect('192.168.1.18',2121);ftp.login();ftp.cwd(REMOTE);ftp.voidcmd('TYPE I')
        names=sorted(Path(n).name for n in ftp.nlst())
        for name in names:
            m=re.fullmatch(r'v135-([0-9]{1,20})-(trace\.jsonl|summary\.json|fault\.json|driver\.log)',name)
            diagnostic=name==Path(d['classLoadLogPath']).name
            if not m and not diagnostic:continue
            captures=[]
            for attempt in range(2):
                data=bytearray();deadline=time.monotonic()+20
                def append(block):
                    assert len(data)+len(block)<=(8*1024*1024 if diagnostic else CAP) and time.monotonic()<deadline
                    data.extend(block)
                ftp.retrbinary('RETR '+REMOTE+'/'+name,append,blocksize=16384);captures.append(bytes(data))
            assert captures[0]==captures[1],name
            path=out/name;path.write_bytes(captures[0]);files.append(binding(path))
            if m and m[2]=='summary.json':
                value=json.loads(captures[0]);assert value['appVersion']=='1.35' and value['buildId']==d['buildId'] and value['runId']==m[1]
                runs[m[1]]={key:value.get(key) for key in ('code','javaManagement','minecraftLibraries','minecraftSupport','nioFilesystem','workerJoined','javaGpu','javaWindow','javaStb','javaAudio','shellExitStage','shellExitCode')}
    report=dict(schema=1,status='stable_raw_project_logs_preserved_not_a_formal_success_receipt',delivery=binding(delivery),source=binding(__file__),files=files,runs=runs,consoleObservationRetrieved=True,fullSuccessValidated=False,maxNativeRecordBytes=CAP,maxDiagnosticBytes=8*1024*1024,formalCollectorDiagnosticCapUnchanged=CAP,nativePlay=False)
    path=out/'capture-report.json';path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],report=str(path),runs=runs)))
if __name__=='__main__':main()
