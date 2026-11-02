"""Private incremental 0.13 build: retain validated Java25/C1/SDL/RADV inputs.

AliLauncher — created and maintained by AliHashemYT. Frozen 0.12 remains intact.
These inherited local archives are NOT a fresh-clone/public-release claim.
"""
import sys, pathlib
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from common import *

def once(t,a,b):
    assert t.count(a)==1,a
    return t.replace(a,b,1)

# Generate original shader words with the existing pinned Khronos validator.
old=json.loads((ROOT/'artifacts/gpu-prototype-build.json').read_text(encoding='utf8'))
compiler=next(x for x in old['inputs'] if Path(x['path']).name=='glslangValidator.exe')
assert bind(compiler['path'])==compiler
shaders=output('java25-lwjgl343-v013-shaders')
r=run([sys.executable,ROOT/'native/gpu/shaders.py','--output',shaders,'--compiler',compiler['path']],shaders,'compile-validate-original-shaders')
assert r['exitCode']==0,r
parts=['/* Original AliLauncher shader, compiled and validated by pinned glslang. */','final class ShaderWords {']
shaderRows=[]
import struct
for name in ['vertex','fragment']:
    p=shaders/(name+'.spv');data=p.read_bytes();words=struct.unpack('<'+'I'*(len(data)//4),data)
    parts.append('static final int[] '+name.upper()+'={'+','.join('0x%08x'%w for w in words)+'};')
    shaderRows.append(bind(p))
parts.append('}')
shaderSource=shaders/'ShaderWords.java';shaderSource.write_text('\n'.join(parts)+'\n',encoding='utf8')

# Apply a fail-closed, private revision to the frozen integration recipe. This
# keeps its checked TLS/CRT/static-library ordering and immutable receipts.
base=P.parent/'build_java25_lwjgl.py';text=base.read_text(encoding='utf8')
text=once(text,"out=output('java25-lwjgl343')","out=output('java25-lwjgl343-v013')")
text=once(text,"HERE/'lwjgl343/Native25Lwjgl.java'","HERE/'v013/Native25Lwjgl.java',Path("+repr(str(shaderSource))+")")
text=once(text,"identity='alilauncher-java25-lwjgl-'","identity='alilauncher-java25-vulkan013-'")
begin=text.index('# Borrow Java\'s window;')
end=text.index("helper=out/'java25_sdl_present.c'",begin)
text=text[:begin]+'''# Retain only the logger prefix; no C Vulkan drawing/resource code is linked.
text=(HERE/'sdl/present_probe.c').read_text(encoding='utf8')
text=text[:text.index('static void capture_sdl_error(void)')]
text+='\\n'+(HERE/'v013/observer.c').read_text(encoding='utf8')
'''+text[end:]
text=once(text,"'compile-borrowed-window-native-renderer'","'compile-observation-only-bridge'")
text=once(text,"'Java_Native25Lwjgl_present'","'Java_Native25Lwjgl_waitFrames','Java_Native25Lwjgl_finish'")
text=once(text,".replace('0.06','0.12')",".replace('0.06','0.13')")
text=once(text,'extern "C" jint JNICALL Java_Native25Lwjgl_present(JNIEnv*,jclass,jlong);',
    'extern "C" jint JNICALL Java_Native25Lwjgl_waitFrames(JNIEnv*,jclass,jint);\nextern "C" jint JNICALL Java_Native25Lwjgl_finish(JNIEnv*,jclass,jint,jint,jint,jint,jlong,jboolean);')
text=once(text,'{const_cast<char*>("present"),const_cast<char*>("(J)I"),reinterpret_cast<void*>(&Java_Native25Lwjgl_present)},',
    '{const_cast<char*>("waitFrames"),const_cast<char*>("(I)I"),reinterpret_cast<void*>(&Java_Native25Lwjgl_waitFrames)},\n                {const_cast<char*>("finish"),const_cast<char*>("(IIIIJZ)I"),reinterpret_cast<void*>(&Java_Native25Lwjgl_finish)},')
text=once(text,'RegisterNatives(c,bridge,4)','RegisterNatives(c,bridge,5)')
text=once(text,"'java25-lwjgl343-build-v1.json'","'java25-lwjgl343-build-v013.json'")
text=once(text,"appVersion='0.12'","appVersion='0.13'")
text=once(text,"drawLoopOwner='native helper on borrowed Java-created window'","drawLoopOwner='Java-LWJGL-Vulkan'")
text=once(text,'javaVulkanDrawLoop=False','javaVulkanDrawLoop=True,shaderPipeline=True')
context=dict(sourceCommit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    sourceBranch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
    trackedWorktreeDirty=bool(subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()),
    revisionSourcesTracked=subprocess.run(['git','ls-files','--error-unmatch',str(P.relative_to(ROOT)).replace('\\','/')+'/build.py',str(P.relative_to(ROOT)).replace('\\','/')+'/Native25Lwjgl.java'],cwd=ROOT,capture_output=True).returncode==0)
assert context['sourceBranch']=='experimental/java25','Keep Java25 isolated from the stable launcher'
text=once(text,'sources=[bind(p) for p in [main,helper,registry,table,*sources]]',
    'sources=[bind(p) for p in [main,helper,registry,table,*sources,HERE/"v013/observer.c",HERE/"v013/build.py",HERE/"build_java25_lwjgl.py"]],sourceContext='+repr(context)+',shaderBinaries='+repr(shaderRows)+',shaderCompiler='+repr(compiler)+',shaderCompileLog='+repr(r))
exec(compile(text,str(base)+'[v013-isolated-revision]','exec'),globals())
resultPath=ROOT/'artifacts/java25-lwjgl343-build-v013.json'
result=json.loads(resultPath.read_text(encoding='utf8'))
symbols=checked([LLVM/'llvm-nm.exe','--defined-only',elf],'verify-no-native-drawing-helper')
symbolText=Path(symbols['log']['path']).read_text(encoding='utf8')
assert 'ali263_present_window' not in symbolText and 'Java_Native25Lwjgl_present' not in symbolText
for name in ['Java_Native25Lwjgl_waitFrames','Java_Native25Lwjgl_finish']:assert name in symbolText,name
result['commands']=commands;result['nativeDrawingHelperLinked']=False
resultPath.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
shutil.copyfile(resultPath,out/'build.json')
