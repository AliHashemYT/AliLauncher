"""Check a private full-JVM link with the native GPU EGL JNI adapter.

No archive/source mutation, packaging, console execution or duplicate-symbol
suppression. A successful link is a build gate only.
"""
from datetime import datetime,timezone
import hashlib,json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent


def binding(path):
    path=Path(path).resolve()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    out=Path('D:/PS4-Java-Builds/gpu-java-combined-link')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,expected=None):
        row=binding(path)
        if expected is not None and row['sha256']!=expected['sha256']:raise ValueError('Changed full-JVM input: '+row['path'])
        if row['path'] in inputs and inputs[row['path']]!=row:raise ValueError('Input changed during combined link')
        inputs[row['path']]=row;return row
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    gpu=read('gpu-java-opengl-bridge-build.json');java=read('openjdk-zero-opengl-candidate.json')
    if gpu['status']!='compiled_and_strict_linked_native_gpu_opengl_jni_bridge' or java['staticBindings']!=4050:raise ValueError('Unexpected candidate surface')
    for report in (gpu,java):
        for row in report['inputs']:bind(row['path'],row)
    bind(__file__)
    original=list(next(row['command'] for row in java['commands'] if '--no-undefined' in row['command']))
    command=list(next(row['command'] for row in gpu['commands'] if '--no-undefined' in row['command']))
    expected_removed={str(Path(java['bridgeObject']['path']).resolve()),str((ROOT/'.deps/openorbis-0.5.4/lib/crt1.o').resolve())}
    additions=[]
    for arg in original[1:]:
        p=Path(arg)
        if p.suffix.lower() not in ('.o','.a') or not p.is_file():continue
        key=str(p.resolve())
        if key in expected_removed or p.name=='diagnostic.o' or 'build\\mesa-ps4' in key or 'build/mesa-ps4' in key:continue
        if arg not in command and key not in {str(Path(x).resolve()) for x in additions}:additions.append(arg)
    if java['tableObject']['path'] not in additions or java['hotspotArchive']['path'] not in additions:raise ValueError('Missing real JVM/table archive')
    first_group=command.index('--start-group')
    command[first_group+1:first_group+1]=additions
    for library in ('-lScePad','-lSceUserService'):
        if library not in command:command.append(library)
    elf=out/'gpu-java-full-layout-link.elf';command[command.index('-o')+1]=str(elf)
    for arg in command:
        if Path(arg).is_file():bind(arg)
    bind(command[0]);env=dict(os.environ);env['PATH']=str(ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin')+os.pathsep+env.get('PATH','')
    result=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=180)
    log=out/'strict-combined-link.log';log.write_text(result.stdout+result.stderr);commands.append({'command':command,'exitCode':result.returncode,'log':bind(log)})
    report={'schema':1,'status':'strict_linked_native_gpu_jvm_layout' if not result.returncode else 'native_gpu_jvm_layout_link_blocked',
        'outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,'gpuBridgeBuild':binding(ROOT/'artifacts/gpu-java-opengl-bridge-build.json'),
        'javaRuntimeBuild':binding(ROOT/'artifacts/openjdk-zero-opengl-candidate.json'),'staticBindings':4050,
        'nativeGpuAdapter':gpu['object'],'jvmArchive':java['hotspotArchive'],'tableObject':java['tableObject'],
        'oldOsmesaBridgeRemoved':True,'oldOsmesaArchivesRemoved':True,'duplicateDefinitionsSuppressed':False,
        'embeddedVmLinked':not result.returncode,'consoleTested':False,'javaGpuIntegrationVerified':False,'videoOutPresented':False,'nativePlay':False,
        'scope':'Actual full-JVM/core/OpenGL JNI dependencies plus native GPU EGL adapter; retained native main does not start the VM. Layout/link proof only, not Java or console execution.'}
    if not result.returncode:report['executable']=bind(elf)
    for row in inputs.values():
        if binding(row['path'])!=row:raise ValueError('Input changed during combined link')
    target=ROOT/'artifacts/gpu-java-combined-jvm-link.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps({'status':report['status'],'report':str(target),'log':str(log)}))
    return result.returncode


if __name__=='__main__':raise SystemExit(main())
