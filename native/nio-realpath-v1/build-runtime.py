"""Extend the actual1.42 runtime by six JNI methods without changing VM/image."""
from datetime import datetime,timezone
from pathlib import Path
import json,os,re,shlex,struct,subprocess
from build import ROOT,LLVM,binding
def main():
    target=ROOT/'artifacts/hotspot-nio-realpath-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-nio-realpath-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in verified:
            value=binding(p)
            if key in inputs:assert inputs[key]==value,key
            inputs[key]=value;verified.add(key)
        if row:assert inputs[key]==row,key
        return inputs[key]
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);native=read('nio-realpath-build-v1.json');reference=read('nio-realpath-reference-v1.json')
    prior=read('hotspot-nio-mutation-v2.json');old=read('gpu-java-window-build-1.43.json')
    assert native['bindingCount']==1 and reference['checks']==1618 and reference['build']==bind(ROOT/'artifacts/nio-realpath-build-v1.json')
    assert old['staticBindings']==prior['staticBindings']==4423
    actual_path=old['actualAudioRuntimeBuild'];bind(actual_path['path'],actual_path);actual=json.loads(Path(actual_path['path']).read_text())
    assert actual['tableSource']==prior['tableSource'] and actual['tableObject']==prior['tableObject']
    for data in (prior,old):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,key
            else:inputs[key]=row
    for data in (native,reference):
        for row in data['inputs']:bind(row['path'],row)
    original=Path(prior['tableSource']['path']);bind(original,prior['tableSource']);text=original.read_text()
    start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
    rows={name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)}
    assert len(rows)==4423
    added=native['nativeBindings'];assert len(added)==1 and not set(added)&rows.keys();declarations=[]
    for i,name in enumerate(added):
        alias='nio_realpath_symbol_'+str(i);declarations.append('extern "C" void '+alias+'(void) __asm__("'+name+'");')
        rows[name]='{"'+name+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')},'
    table=out/'zero-builtin-table.cpp';table.write_text(text[:start]+'\n'.join(declarations)+'\nstatic const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[n] for n in sorted(rows))+text[end:]);bind(table)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,n):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(n+'.rsp');args=[a.replace('\\','/') for a in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    c=list(next(x['command'] for x in prior['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(original)))
    obj=out/'zero-builtin-table.o';c[c.index('-c')+1]=str(table);c[c.index('-o')+1]=str(obj);run(c,'compile-native-registry');bind(obj)
    c=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
    assert c.count(prior['tableObject']['path'])==1;c[c.index(prior['tableObject']['path'])]=str(obj)
    archive=native['archive'];bind(archive['path'],archive)
    assert c.count('-lc')==1
    assert archive['path'] not in c;c.insert(c.index(old['activeJvmArchive']['path']),archive['path'])
    elf=out/'nio-mutation-candidate.elf';c[c.index('-o')+1]=str(elf)
    assert '--no-undefined' in c and '--allow-multiple-definition' not in c
    for p in c:
        if Path(p).is_file():bind(p)
    run(c,'strict-current-session-link');bind(elf)
    nm=run([LLVM/'llvm-nm.exe','--defined-only',elf],'defined-symbols')
    for name in added:assert re.search(r'\bT\s+'+name+r'$',nm,re.M),name
    assert re.search(r'\bT\s+VerifyClassForMajorVersion$',nm,re.M)
    # Keep the existing compatibility definition; the new adapter has no
    # undefined lstat reference and resolves only the firmware entrypoint.
    assert re.search(r'\bT\s+lstat$',nm,re.M)
    undefined=run([LLVM/'llvm-nm.exe','--undefined-only',native['units'][0]['object']['path']],'realpath-adapter-undefined')
    assert re.search(r'\bU\s+ps4jvm_mut_lstat$',undefined,re.M)
    dynamic=run([LLVM/'llvm-readelf.exe','--dyn-syms',elf],'dynamic-symbols')
    for name in ('__error','sceKernelMkdir','sceKernelChmod','sceKernelRmdir','sceKernelUnlink','sceKernelRename','sceKernelDlsym','sceKernelGetModuleList','sceKernelGetModuleInfo','sceKernelQueryMemoryProtection'):
        assert re.search(r'\bUND\s+'+name+r'\s*$',dynamic,re.M),name
    raw=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw)
    tls=[struct.unpack_from('<IIQQQQQQ',raw,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',raw,h[5]+i*h[9])[0]==7]
    assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    for key in verified:assert binding(key)==inputs[key],key
    value=dict(schema=1,status='strict_linked_current_zipfs_vm_with_checked_realpath_binding',outputDirectory=str(out),
        nativeBuild=bind(ROOT/'artifacts/nio-realpath-build-v1.json'),nativeReference=bind(ROOT/'artifacts/nio-realpath-reference-v1.json'),
        baselineRegistry=bind(ROOT/'artifacts/hotspot-nio-mutation-v2.json'),baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.43.json'),
        hotspotArchive=old['activeJvmArchive'],runtimeImage=old['runtimeImage'],tableSource=bind(table),tableObject=bind(obj),nativeArchives=[archive],
        libcChanged=False,compatArchiveChanged=False,canonicalizerBackend=native['canonicalizerBackend'],symlinkResolutionSupported=False,relativePathsSupported=False,
        staticBindings=4424,preservedBindings=4423,addedBindings=added,strictLink=bind(elf),tls=dict(fileBytes=4608,memoryBytes=4608,alignment=32),
        kernelLstatResolvedAtRuntime=True,hotspotArchiveChanged=False,javaImageChanged=False,firmwareModulesChanged=False,commands=commands,inputs=list(inputs.values()),
        completeSourceClosureReverificationRequiredBeforeDelivery=True,packaged=False,uploaded=False,consoleTested=False,nativePlay=False,
        scope='All4423 existing registry rows and six mutation adapters preserved; one checked absolute realpath JNI addition. Symlinks explicitly unsupported. Same source ZIP image, VM and graphics archives. Target ZIP lifecycle remains unverified.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],bindings=4424,report=str(target))))
if __name__=='__main__':main()
