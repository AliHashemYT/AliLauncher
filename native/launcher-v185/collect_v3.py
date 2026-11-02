"""Collect one hash-bound game JIT run, including incomplete live telemetry."""
from pathlib import Path
from datetime import datetime,timezone
from ftplib import FTP
import argparse,json,re,time
from common import ROOT,bind
from evidence_launcher import evaluate,strict
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run');a=ap.parse_args()
    if a.run and not re.fullmatch('[0-9]{1,20}',a.run):ap.error('decimal run ID required')
    dp=ROOT/'artifacts/native-launcher-delivery-1.85-v2.json';d=strict(dp.read_text());assert d['transferVerified']is True and d['package']['sha256']==d['packageReadback']['sha256']
    out=Path('H:/PS4-Java-Builds/minecraft-c1-console-1.85')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);errors=[];raw={};files=[];snapshots=[];run=a.run;deadline=time.monotonic()+300
    try:
        with FTP(timeout=30)as ftp:
            ftp.connect('192.168.1.18',2121);ftp.login();ftp.voidcmd('TYPE I');ftp.cwd('/data/ps4java/gpu-probe');names=[Path(n).name for n in ftp.nlst()]
            traces={re.fullmatch(r'v185-([0-9]{1,20})-trace.jsonl',n).group(1):n for n in names if re.fullmatch(r'v185-([0-9]{1,20})-trace.jsonl',n)}
            if run:assert run in traces
            else:
                stamps=sorted((ftp.sendcmd('MDTM '+n),r)for r,n in traces.items());assert stamps and(len(stamps)==1 or stamps[-1][0]!=stamps[-2][0]),'No unique latest run';run=stamps[-1][1]
            wanted=[n for n in names if n.startswith('v185-'+run+'-')or n=='v185-'+d['buildId']+'-'+run+'-class-load.log'or n=='hs_err_gpu1.85.log']
            def fetch(name):
                data=bytearray()
                def block(b):
                    if len(data)+len(b)>16*1024*1024 or time.monotonic()>deadline:raise ValueError('bounded evidence collection exceeded')
                    data.extend(b)
                try:ftp.retrbinary('RETR '+name,block,65536)
                except Exception:
                    p=out/('partial-'+name);p.write_bytes(data);files.append(bind(p));raise
                return bytes(data)
            for n in sorted(wanted):
                assert re.fullmatch('[A-Za-z0-9_.-]+',n)
                first=fetch(n);p=out/n;p.write_bytes(first);files.append(bind(p));raw[n]=first
                second=fetch(n);stable=first==second;snapshots.append(dict(name=n,stable=stable))
                if not stable:
                    p=out/('second-read-'+n);p.write_bytes(second);files.append(bind(p));errors.append('changing live record: '+n)
    except Exception as e:errors.append(type(e).__name__+': '+str(e))
    result=evaluate(raw,d,str(run))
    # Preserve live progress but suppress final success claims on changing data.
    if errors:
        for k in ('normalGameplayModeVerified','legacyProbesSkipped','expandedSuiteVerified','actualGameC1MethodObserved','titleObserved','worldAndPlayerObserved','normalExitEvidence','persistentOpenALProviderObserved','nonzeroAudioPcmObserved','normalMinecraftExitHookObserved','normalExitToPS4ShellObserved'):result[k]=False
    report=dict(schema=1,status='real_Minecraft_C1_evidence_preserved',runId=run,buildId=d['buildId'],packageSha256=d['package']['sha256'],delivery=bind(dp),collector=bind(__file__),predicate=bind(Path(__file__).with_name('evidence_launcher.py')),basePredicate=bind(Path(__file__).with_name('evidence.py')),files=files,snapshots=snapshots,collectionErrors=errors,**result)
    p=out/'receipt.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(p),runId=run,errors=errors+result['errors'],c1=result['actualGameC1MethodObserved'],title=result['titleObserved'],world=result['worldAndPlayerObserved'],exit=result['normalExitEvidence'])))
if __name__=='__main__':main()
