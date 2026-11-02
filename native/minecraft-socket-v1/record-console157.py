"""Qualify both actual157 attempts, including the nonzero Minecraft exit."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-console-1.57-blocked.json';assert not target.exists()
 p=sorted(Path('D:/PS4-Java-Builds/minecraft-console-1.57').glob('run-*/console-receipt.json'))[-1];d=json.loads(p.read_text());delivery=ROOT/'artifacts/gpu-window-delivery-1.57.json';assert binding(delivery)==d['delivery']
 for r in d['files']:assert binding(r['path'])==r
 assert len(d['runs'])==2
 for r in d['runs']:
  assert r['directHeapVerified'] and r['priorWorkloadVerified'] and not r['nativeTitleVerified']
  g=r['minecraftStartup'];assert g['invoked'] and g['phase']==2 and g['preflightFiles']==g['expectedPreflightFiles']==48 and g['vmExitHookCalled'] and g['vmExitCode']==-1 and g['submitted']==0
  text=(p.parent/('v157-'+r['runId']+'-minecraft.log')).read_text()
  assert "java.lang.UnsatisfiedLinkError: 'int sun.nio.ch.Net.available(java.io.FileDescriptor)'" in text and 'Initializing game' in text and 'Datafixer optimizations' in text
 result=dict(schema=1,status='real_minecraft_initialization_blocked_by_missing_socket_available',receipt=binding(p),delivery=binding(delivery),packageSha256=d['packageSha256'],buildId=d['buildId'],runIds=[r['runId'] for r in d['runs']],directHeapAuditPassed=True,prior411And19ManagementChecksPassed=True,tlsChecksPerRun=53,tlsScenariosPerRun=7,actualMainInvoked=True,full48FilePreflightPassed=True,datafixerBootstrapObserved=True,gameWindowOpened=False,minecraftExitCode=-1,consoleTitleVerified=False,nativePlay=False,firstFatalJavaError="java.lang.UnsatisfiedLinkError: int sun.nio.ch.Net.available(java.io.FileDescriptor)",source=binding(__file__),scope='User observed normal home return without title. The shell return follows Minecraft System.exit(-1), not a successful game shutdown. OSHI hardware inventory warnings are nonfatal before this error. Full TLS53 is the existing loopback SSLEngine test, not live production HTTPS.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
