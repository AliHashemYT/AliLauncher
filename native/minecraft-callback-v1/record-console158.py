"""Preserve158 fatal callback frames; distinguish improved startup from title."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2]
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/minecraft-console-1.58-crash.json';assert not target.exists()
 p=sorted(Path('D:/PS4-Java-Builds/minecraft-console-1.58').glob('run-*/console-receipt.json'))[-1];d=json.loads(p.read_text());assert len(d['runs'])==1;r=d['runs'][0];assert r['associatedFatalError'] and r['runId']=='2121076'
 for row in d['files']:assert binding(row['path'])==row
 fatal=(p.parent/'hs_err_gpu1.58.log').read_text();game=(p.parent/'v158-2121076-minecraft.log').read_text();trace=[json.loads(l) for l in (p.parent/'v158-2121076-trace.jsonl').read_text().splitlines()];stages=[r.get('javaStage') for r in trace]
 assert "SIGBUS (0xa) at pc=0x0000000000000000" in fatal and 'org.lwjgl.system.MemoryUtil.memGlobalRefToObject' in fatal and 'com.mojang.blaze3d.platform.GLX._initGlfw' in fatal and '0x0000000000414b70' in fatal
 assert stages.index('Java socket stream local frame end')<stages.index('Minecraft actual Main invoked') and 'Setting user: PS4JavaDemo' in game and 'Failed to verify authentication' in game and 'sun.nio.ch.Net.available' not in game
 sp=ROOT/'artifacts/gpu-java-window-build-1.58.json';s=json.loads(sp.read_text());tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-nm.exe';n=subprocess.check_output([str(tool),'-n','--defined-only',s['executable']['path']],text=True);line=next(l for l in n.splitlines() if re.fullmatch(r'0*14b70 t glfw_error',l));assert int(line.split()[0],16)+0x400000==0x414b70
 value=dict(schema=1,status='actual_minecraft_glfw_callback_ownership_crash',receipt=binding(p),session=binding(sp),packageSha256=d['packageSha256'],buildId=d['buildId'],runId=r['runId'],source=binding(__file__),previousSocketGatePassedByVerifiedControlFlow=True,previous411And19AndNew35ReachedMain=True,actualMainReached=True,authenticationFailureNowCatchable=True,certificateValidationStillEnabled=True,productionTrustStillAbsent=True,fatalSignal='SIGBUS',faultPc=0,fatalJavaNative='org.lwjgl.system.MemoryUtil.memGlobalRefToObject',caller='org.lwjgl.glfw.GLFW.glfwSetErrorCallback -> com.mojang.blaze3d.platform.GLX._initGlfw',nativePreviousCallbackAddress='0x414b70',actualElfSymbol=line,loadBias='0x400000',normalVmExitRecorded=False,nativeTitleVerified=False,nativePlay=False,scope='Prior probes lack final summary after fatal signal; their passing gates follow the checked sequential control flow into original Main. ELF maps the previous callback pointer to native window probe glfw_error, not a libffi Java closure. No game window/title or game-performance claim.')
 target.write_text(json.dumps(value,indent=2)+'\n');print(str(target))
if __name__=='__main__':main()
