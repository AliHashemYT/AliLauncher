"""Record exact console blocker, with separate pregame and game-exit evidence."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-console-1.59-blocked.json';assert not target.exists()
 p=Path('D:/PS4-Java-Builds/minecraft-console-1.59/run-20261021T043907983711Z/console-receipt.json');d=json.loads(p.read_text())
 for row in d['files']:assert binding(row['path'])==row
 pre,exit=d['runs'];assert pre['record']=='pregame.json' and exit['record']=='minecraft-exit.json'
 assert all(r['priorWorkloadVerified'] and r['socketVerified'] and r['callbackScopeVerified'] for r in (pre,exit))
 assert exit['minecraftStartup']['preflightFiles']==48 and exit['minecraftStartup']['invoked'] and exit['minecraftStartup']['vmExitHookCalled'] and exit['minecraftStartup']['vmExitCode']==-1
 log=p.parent/'v159-1771331-minecraft.log';text=log.read_text()
 assert 'java.lang.IllegalStateException: OpenGL library has not been loaded.' in text and 'org.lwjgl.opengl.GL.createCapabilities(GL.java:351)' in text
 assert 'memGlobalRefToObject' not in text and not exit['nativeTitleVerified']
 result=dict(schema=1,status='actual_minecraft_missing_opengl_function_provider',receipt=binding(p),gameLog=binding(log),source=binding(__file__),buildId=d['buildId'],packageSha256=d['packageSha256'],runId=exit['runId'],priorWorkloadVerified=True,socketStream35Verified=True,nativeCallbackScopeVerified=True,actualMainReached=True,preflightFiles=48,gameJvmExitCode=-1,userReportedHomeWithoutTitle=True,normalGameShutdown=False,blocker='java.lang.IllegalStateException: OpenGL library has not been loaded.',site='org.lwjgl.opengl.GL.createCapabilities',certificateValidationStillEnabled=True,productionTrustStillAbsent=True,nativeTitleVerified=False,nativePlay=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
