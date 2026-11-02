"""Check the actual linked startup order and pre-mutex raw return observation."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':sha}
report_path=ROOT/'artifacts/gpu-java-window-build-1.35.json'
r=json.loads(report_path.read_text());elf=Path(r['executable']['path']);assert binding(elf)==r['executable']
tool=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/llvm-objdump.exe'
names=('main','ps4java_gpu_video_initialize','__wrap_sceVideoOutOpen')
text=subprocess.check_output([str(tool),'--disassemble-symbols='+','.join(names),str(elf)],text=True)
log=Path(r['outputDirectory'])/'video-startup-disassembly.txt';log.write_text(text)
def body(name):
    return text.split('<'+name+'>:',1)[1].split('\n\n',1)[0]
def calls(name):return re.findall(r'callq\s+0x[0-9a-f]+ <([^>]+)>',body(name))
main_calls=calls('main');helper_calls=calls('ps4java_gpu_video_initialize');open_calls=calls('__wrap_sceVideoOutOpen')
assert main_calls.count('ps4java_gpu_video_initialize')==1
assert main_calls.index('ps4java_gpu_video_initialize')<main_calls.index('pthread_create')
assert '$0x80000022, %edi' in body('ps4java_gpu_video_initialize')
assert helper_calls==['ps4java_gpu_trace','sceSysmoduleLoadModuleInternal@plt','ps4java_gpu_trace']
assert open_calls==['ps4java_gpu_trace','sceVideoOutOpen@plt','ps4java_gpu_trace','pthread_mutex_lock@plt',
                   'pthread_mutex_unlock@plt','ps4java_gpu_trace']
proof={'schema':1,'status':'passed_actual_linked_video_service_startup_order','sourceExecutable':r['executable'],
       'videoOutInitializedBeforeWorker':True,'videoOutInternalModuleId':'0x80000022',
       'rawVideoOpenReturnObservedBeforeMutex':True,'consoleTested':False,'crashCauseConfirmed':False,
       'inputs':[binding(__file__),binding(report_path),binding(tool),binding(log)]}
target=ROOT/'artifacts/gpu-video-startup-link-1.35.json';assert not (ROOT/'artifacts/gpu-window-delivery-1.35.json').exists()
target.write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps({'status':proof['status'],'report':str(target)}))
