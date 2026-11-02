"""Record actual160 graphics progress and native file-force blocker."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-console-1.60-blocked.json';assert not target.exists()
 p=Path('D:/PS4-Java-Builds/minecraft-console-1.60/run-20261021T054939513152Z/console-receipt.json');d=json.loads(p.read_text())
 for row in d['files']:assert binding(row['path'])==row
 pre,ex=d['runs'];assert pre['record']=='pregame.json' and ex['record']=='minecraft-exit.json'
 assert all(r['priorWorkloadVerified'] and r['socketVerified'] and r['callbackScopeVerified'] for r in (pre,ex))
 game=ex['minecraftStartup'];assert game['preflightFiles']==48 and game['invoked'] and game['vmExitHookCalled'] and game['vmExitCode']==-1
 log=p.parent/'v160-1898214-minecraft.log';t=log.read_text()
 assert 'REAL_MINECRAFT real_glfw_opengl_provider_installed' in t and 'Reloading ResourceManager: vanilla' in t
 assert "java.lang.UnsatisfiedLinkError: 'int sun.nio.ch.FileDispatcherImpl.force0(java.io.FileDescriptor, boolean)'" in t
 assert 'Backend API: zink Vulkan 1.3(PlayStation 4 Liverpool' in t and 'OpenGL library has not been loaded.' not in t
 result=dict(schema=1,status='actual_minecraft_title_initialization_blocked_by_file_force_native',receipt=binding(p),gameLog=binding(log),source=binding(__file__),buildId=d['buildId'],packageSha256=d['packageSha256'],runId=ex['runId'],priorWorkloadVerified=True,socketStream35Verified=True,nativeCallbackScopeVerified=True,explicitGlProviderInstalled=True,actualMainReached=True,vanillaResourceReloadStarted=True,actualGpuRendererReported=True,renderer='Zink Vulkan1.3 / PS4 Liverpool RADV / Mesa26.3.0-devel',gpuConformanceEstablished=False,preflightFiles=48,gameJvmExitCode=-1,userReportedHomeWithoutTitle=True,normalGameShutdown=False,blocker='sun.nio.ch.FileDispatcherImpl.force0(FileDescriptor,boolean)',site='FileChannel.force -> Minecraft directory lock -> actual TitleScreen init',certificateValidationStillEnabled=True,productionTrustStillAbsent=True,nativeTitleVerified=False,nativePlay=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
