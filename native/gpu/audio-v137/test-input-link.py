"""Inspect input ownership calls in the final native executable."""
from pathlib import Path
import json,re,subprocess
from build import binding
ROOT=Path(__file__).resolve().parents[3];path=ROOT/'artifacts/gpu-java-window-build-1.37.json';r=json.loads(path.read_text());elf=Path(r['executable']['path']);assert binding(elf)==r['executable']
tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe';names=['ps4jvm_zero_bootstrap_probe','__wrap_glfwInit','__wrap_glfwTerminate','ps4java_gpu_input_configure_orbis','open_source','close_source']
readelf=tool.parent/'llvm-readelf.exe';dynamic=subprocess.check_output([str(readelf),'-d',str(elf)],text=True)
modules=re.findall(r'\(NEEDED\)\s+Shared library: \[([^\]]+)\]',dynamic)
expected={'libkernel.so','libSceGnmDriver.so','libSceVideoOut.so','libSceSystemService.so','libSceSysmodule.so','libScePad.so','libSceUserService.so','libSceAudioOut.so','libSceKeyboard.so','libSceMouse.so','libSceNet.so'}
assert len(modules)==len(expected) and set(modules)==expected,'Invalid/duplicate native module imports'
text=subprocess.check_output([str(tool),'--disassemble-symbols='+','.join(names),str(elf)],text=True)
def body(name):
 marker='<'+name+'>:';assert text.count(marker)==1,name;return text.split(marker,1)[1].split('\n\n',1)[0]
def before(name,a,b):
 s='\n'.join(line for line in body(name).splitlines() if re.search(r'\bcallq?\s',line));assert s.count('<'+a+'>')==s.count('<'+b+'>')==1 and s.index('<'+a+'>')<s.index('<'+b+'>'),(name,a,b)
before('ps4jvm_zero_bootstrap_probe','ps4java_gpu_input_configure_orbis','JNI_CreateJavaVM')
before('__wrap_glfwInit','glfwInit','ps4java_gpu_input_start');before('__wrap_glfwInit','glfwTerminate','ps4java_gpu_input_stop');before('__wrap_glfwTerminate','glfwTerminate','ps4java_gpu_input_stop')
for n in ('scePadOpen','sceKeyboardOpen','sceMouseOpen'):assert '<'+n+'@plt>' in body('open_source') or '<'+n+'>' in body('open_source'),n
for n in ('scePadClose','sceKeyboardClose','sceMouseClose'):assert '<'+n+'@plt>' in body('close_source') or '<'+n+'>' in body('close_source'),n
log=Path(r['outputDirectory'])/'input-lifecycle-disassembly.txt';log.write_text(text)
report=dict(schema=1,status='passed_actual_compiled_gpu_input_lifecycle',sourceExecutable=r['executable'],sessionBuild=binding(path),neededModules=modules,configuredBeforeVmCreation=True,glfwInitializationBeforeInputOpen=True,glfwTerminationBeforeInputClose=True,publicFirmwareDeviceOpenClosePreserved=True,inputs=[binding(p) for p in [__file__,path,tool,readelf,log]],consoleTested=False,nativePlay=False,scope='Final compiled call routing, exact11 module imports including the added SceNet resolver dependency, and source/ELF binding; no target code execution or physical input claim.')
out=ROOT/'artifacts/gpu-input-link-reference-1.37.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'])))
