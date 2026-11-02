"""Strict-link the 24 checked NIO additions with the accepted VM and GPU session.

Only the native lookup table changes. All510 HotSpot/archive members and the
existing1.33 Java/GPU/input/audio session objects remain byte-identical.
"""
from datetime import datetime,timezone
import importlib.util,json,os,re,shlex,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('nio_stream_build',Path(__file__).with_name('build.py'));b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

def main():
    target=ROOT/'artifacts/hotspot-nio-fs-stream-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-nio-fs-stream-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[];verified=set()
    def bind(p,expected=None):
        key=str(Path(p).resolve())
        if key not in verified:
            value=b.binding(p)
            if key in inputs:assert inputs[key]['sha256']==value['sha256'],str(p)
            inputs[key]=value;verified.add(key)
        value=inputs[key]
        if expected:assert value['sha256']==expected['sha256'],str(p)
        return value
    def read(name):
        p=ROOT/'artifacts'/name;bind(p);return json.loads(p.read_text())
    bind(__file__);old=read('hotspot-legacy-verifier-v1.json');session=read('gpu-java-window-build-1.33.json')
    fs=read('nio-fs-build-v1.json');fs_ref=read('nio-fs-reference-v1.json');streams=read('nio-stream-build-v1.json');stream_ref=read('nio-stream-reference-v1.json')
    assert fs['jniExportCount']==10 and fs_ref['totalChecks']==334 and fs_ref['concurrentDirectoryLifecycles']==800
    assert streams['bindingCount']==14 and stream_ref['checks']==77
    assert old['compiled']==old['selected']==510 and old['staticBindings']==4347
    # Inherit prior provenance, deferring its full18GB closure rehash to the
    # delivery gate. Directly used source/object/archive inputs are checked now.
    for item in old['inputs']:
        key=str(Path(item['path']).resolve())
        if key not in inputs:inputs[key]=item
    for report in (fs,fs_ref,streams,stream_ref):
        for value in report['inputs']:bind(value['path'],value)
    original=old['tableSource'];bind(original['path'],original);text=Path(original['path']).read_text()
    start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
    rows={name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)}
    assert len(rows)==4347
    added=fs['requiredSymbols']+streams['nativeBindings'];assert len(set(added))==24 and not set(added)&set(rows)
    decl=[]
    for i,name in enumerate(added):
        alias='nio_fs_stream_symbol_'+str(i);decl.append('extern "C" void '+alias+'(void) __asm__("'+name+'");')
        rows[name]='{"'+name+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')},'
    table=out/'zero-builtin-table.cpp';table.write_text(text[:start]+'\n'.join(decl)+'\nstatic const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[n] for n in sorted(rows))+text[end:]);bind(table)
    init=read('hotspot-nio-init-v1.json')
    command=list(next(x['command'] for x in init['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(Path(original['path']))))
    obj=out/'zero-builtin-table.o';command[command.index('-c')+1]=str(table);command[command.index('-o')+1]=str(obj)
    env=dict(os.environ);env['PATH']=str(b.LLVM)+os.pathsep+env.get('PATH','')
    def run(c,name):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c or len(subprocess.list2cmdline(c))>24000:
            response=out/(name+'.rsp');args=[arg.replace('\\','/') for arg in c[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([arg]) for arg in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8')
        commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log)
        return p.stdout
    run(command,'compile-expanded-native-table');bind(obj)
    command=list(next(x['command'] for x in session['commands'] if '-pie' in x['command']))
    previous=old['tableObject']['path'];assert command.count(previous)==1;command[command.index(previous)]=str(obj)
    for archive in (fs['archive'],streams['archive']):
        bind(archive['path'],archive);command.insert(command.index(session['activeJvmArchive']['path'])+1,archive['path'])
    elf=out/'nio-fs-stream-candidate.elf';command[command.index('-o')+1]=str(elf)
    assert '--no-undefined' in command and '--allow-multiple-definition' not in command
    for arg in command:
        if Path(arg).is_file():bind(arg)
    run(command,'strict-current-vm-session-link');bind(elf)
    symbols=run([b.LLVM/'llvm-nm.exe','--defined-only',elf],'final-native-symbols')
    for name in added:assert re.search(r'\bT\s+'+name+r'$',symbols,re.M),name
    assert re.search(r'\bT\s+VerifyClassForMajorVersion$',symbols,re.M)
    raw=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw)
    tls=[struct.unpack_from('<IIQQQQQQ',raw,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',raw,h[5]+i*h[9])[0]==7]
    assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    for key in verified:assert b.binding(key)==inputs[key]
    result=dict(schema=1,status='strict_linked_current_vm_with_24_nio_fs_stream_bindings',outputDirectory=str(out),
                sourceCommit=b.PIN,baselineVm=bind(ROOT/'artifacts/hotspot-legacy-verifier-v1.json'),baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.33.json'),
                filesystemBuild=bind(ROOT/'artifacts/nio-fs-build-v1.json'),filesystemReference=bind(ROOT/'artifacts/nio-fs-reference-v1.json'),
                streamBuild=bind(ROOT/'artifacts/nio-stream-build-v1.json'),streamReference=bind(ROOT/'artifacts/nio-stream-reference-v1.json'),
                hotspotArchive=bind(session['activeJvmArchive']['path'],session['activeJvmArchive']),tableSource=bind(table),tableObject=bind(obj),
                nativeArchives=[bind(x['archive']['path'],x['archive']) for x in (fs,streams)],staticBindings=4371,preservedBindings=4347,
                addedBindings=added,registryCapacity=8192,preservedHotspotMembers=510,hotspotSourceChanged=False,javaImageChanged=False,
                strictLink=bind(elf),tls=dict(fileBytes=4608,memoryBytes=4608,alignment=32),commands=commands,inputs=list(inputs.values()),
                inheritedSourceClosureReverified=False,completeSourceClosureReverificationRequiredBeforeDelivery=True,
                packaged=False,uploaded=False,consoleTested=False,javaFilesStreamVerifiedOnPs4=False,cryptoVerifiedOnPs4=False,nativePlayEnabled=False,
                scope='24 implementations linked into the exact current VM/GPU session dependency closure, preserving all prior HotSpot members and Java image. Not a new probe, package or console success. Automatic Java filesystem/crypto fixture and delivery verification still required.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=result['status'],bindings=4371,report=str(target))))
if __name__=='__main__':main()
