"""Preserve stable1.54 project records and matching build/run VM diagnostics."""
from datetime import datetime,timezone
from ftplib import FTP
from pathlib import Path
import hashlib,json,re,time
ROOT=Path(__file__).resolve().parents[2];REMOTE='/data/ps4java/gpu-probe';CAP=2*1024*1024
def binding(p):
    p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    delivery=ROOT/'artifacts/gpu-window-delivery-1.54.json';d=json.loads(delivery.read_text());assert d['transferVerified'] and d['appVersion']=='1.54'
    out=Path('D:/PS4-Java-Builds/gpu-window-console-1.54-preflight')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    runs={};files=[];diagnostics={}
    with FTP(timeout=10) as ftp:
        ftp.connect('192.168.1.18',2121);ftp.login();ftp.cwd(REMOTE);ftp.voidcmd('TYPE I')
        pattern=re.escape(Path(d['classLoadLogPath']).name).replace(r'\{run\}',r'([0-9]{1,20})')
        for name in sorted(Path(n).name for n in ftp.nlst()):
            match=re.fullmatch(r'v154-([0-9]{1,20})-(trace\.jsonl|summary\.json|fault\.json|driver\.log)',name);diagnostic=re.fullmatch(pattern,name)
            if not match and not diagnostic:continue
            copies=[]
            for _ in range(2):
                data=bytearray();deadline=time.monotonic()+25
                def append(block):
                    assert len(data)+len(block)<=(8*1024*1024 if diagnostic else CAP) and time.monotonic()<deadline;data.extend(block)
                ftp.retrbinary('RETR '+REMOTE+'/'+name,append,blocksize=16384);copies.append(bytes(data))
            assert copies[0]==copies[1],name
            path=out/name;path.write_bytes(copies[0]);files.append(binding(path))
            if diagnostic:diagnostics[diagnostic[1]]=binding(path)
            if match and match[2]=='summary.json':
                value=json.loads(copies[0]);assert value['appVersion']=='1.54' and value['buildId']==d['buildId'] and value['runId']==match[1]
                runs[match[1]]={k:value.get(k) for k in ('code','javaManagement','minecraftLibraries','minecraftSupport','nioFilesystem','javaXml','javaSelector','javaTcp','javaOptions','javaAudioFormat','javaZipfs','javaMinecraftEntry','networkPrerequisites','javaEc','javaTls','workerJoined','javaGpu','javaWindow','javaStb','javaAudio')}
    result=dict(schema=1,status='stable_raw_project_logs_preserved_not_a_formal_success_receipt',delivery=binding(delivery),source=binding(__file__),files=files,runs=runs,perRunDiagnostics=diagnostics,fullSuccessValidated=False,maxNativeRecordBytes=CAP,maxDiagnosticBytes=8*1024*1024,nativePlay=False)
    path=out/'capture-report.json';path.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],report=str(path),runs=runs)))
if __name__=='__main__':main()
