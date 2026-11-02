"""Extend4398 bindings with17 TCP entries; replace only the extended Net archive."""
from datetime import datetime,timezone
from pathlib import Path
import json,os,re,shlex,subprocess,struct
from build import ROOT,LLVM,binding

def main():
    target=ROOT/'artifacts/hotspot-nio-tcp-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-nio-tcp-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(p,row=None):
        key=str(Path(p).resolve())
        if key not in verified:
            v=binding(p)
            if key in inputs:assert inputs[key]==v,key
            inputs[key]=v;verified.add(key)
        if row:assert inputs[key]==row,key
        return inputs[key]
    def read(n):p=ROOT/'artifacts'/n;bind(p);return json.loads(p.read_text())
    bind(__file__);native=read('nio-tcp-build-v1.json');reference=read('nio-tcp-reference-v1.json')
    prior=read('hotspot-nio-selector-v1.json');old=read('gpu-java-window-build-1.38.json')
    assert native['bindingCount']==37 and native['addedBindingCount']==17 and reference['checks']==280 and reference['build']==bind(ROOT/'artifacts/nio-tcp-build-v1.json')
    assert old['staticBindings']==prior['staticBindings']==4398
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
    assert len(rows)==4398
    added=native['addedBindings'];assert len(added)==17 and not set(added)&rows.keys();declarations=[]
    for i,name in enumerate(added):
        alias='nio_tcp_symbol_'+str(i);declarations.append('extern "C" void '+alias+'(void) __asm__("'+name+'");')
        rows[name]='{"'+name+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')},'
    table=out/'zero-builtin-table.cpp';table.write_text(text[:start]+'\n'.join(declarations)+'\nstatic const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[n] for n in sorted(rows))+text[end:]);bind(table)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,n):
        c=list(map(str,c));bind(c[0]);execution=c;response=None
        if '-pie' in c:
            response=out/(n+'.rsp');args=[a.replace('\\','/') for a in c[1:]];response.write_text('\n'.join(subprocess.list2cmdline([a]) for a in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execution=[c[0],'@'+str(response)]
        p=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
    c=list(next(x['command'] for x in prior['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==str(original)))
    obj=out/'zero-builtin-table.o';c[c.index('-c')+1]=str(table);c[c.index('-o')+1]=str(obj);run(c,'compile-native-registry');bind(obj)
    c=list(next(x['command'] for x in old['commands'] if '-pie' in x['command']))
    assert c.count(prior['tableObject']['path'])==1;c[c.index(prior['tableObject']['path'])]=str(obj)
    archive=native['archive'];bind(archive['path'],archive);replaced=native['replacedArchive'];bind(replaced['path'],replaced)
    assert c.count(replaced['path'])==1 and replaced in prior['nativeArchives'];c[c.index(replaced['path'])]=archive['path']
    elf=out/'nio-tcp-candidate.elf';c[c.index('-o')+1]=str(elf)
    assert '--no-undefined' in c and '--allow-multiple-definition' not in c
    for p in c:
        if Path(p).is_file():bind(p)
    run(c,'strict-current-session-link');bind(elf)
    nm=run([LLVM/'llvm-nm.exe','--defined-only',elf],'defined-symbols')
    for name in added:assert re.search(r'\bT\s+'+name+r'$',nm,re.M),name
    assert re.search(r'\bT\s+VerifyClassForMajorVersion$',nm,re.M)
    raw=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw)
    tls=[struct.unpack_from('<IIQQQQQQ',raw,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',raw,h[5]+i*h[9])[0]==7]
    assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    for key in verified:assert binding(key)==inputs[key]
    value=dict(schema=1,status='strict_linked_current_vm_with_seventeen_tcp_bindings',outputDirectory=str(out),
        nativeBuild=bind(ROOT/'artifacts/nio-tcp-build-v1.json'),nativeReference=bind(ROOT/'artifacts/nio-tcp-reference-v1.json'),
        baselineRegistry=bind(ROOT/'artifacts/hotspot-nio-selector-v1.json'),baselineSession=bind(ROOT/'artifacts/gpu-java-window-build-1.38.json'),
        hotspotArchive=old['activeJvmArchive'],runtimeImage=old['runtimeImage'],tableSource=bind(table),tableObject=bind(obj),nativeArchives=[archive],
        staticBindings=4415,preservedBindings=4398,addedBindings=added,replacedArchive=replaced,strictLink=bind(elf),tls=dict(fileBytes=4608,memoryBytes=4608,alignment=32),
        hotspotArchiveChanged=False,javaImageChanged=False,firmwareModulesChanged=False,commands=commands,inputs=list(inputs.values()),
        completeSourceClosureReverificationRequiredBeforeDelivery=True,packaged=False,uploaded=False,consoleTested=False,nativePlay=False,
        scope='Strict current-runtime link of the real TCP/channel closure. All4398 registry rows preserved;17 added. The old Net initializer unit is extended in a replacement archive containing exact old queue/pipe objects. No VM/image/firmware dependency change. Target TCP/TLS unverified.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],bindings=4415,report=str(target))))
if __name__=='__main__':main()
