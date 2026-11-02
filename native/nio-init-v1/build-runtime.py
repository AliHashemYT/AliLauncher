"""Extend the enabled VM registry/table with seven verified initializer exports."""
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,struct,subprocess
from pathlib import Path
from build import ROOT,LLVM,binding,NAMES

def main():
    target=ROOT/'artifacts/hotspot-nio-init-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-nio-init-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs,commands={},[]
    def bind(path,row=None):
        path=Path(path).resolve();key=str(path)
        if key not in inputs:inputs[key]=binding(path)
        value=inputs[key]
        if row:assert value==row,str(path)
        return value
    def read(name):
        path=ROOT/'artifacts'/name;bind(path);return json.loads(path.read_text())
    bind(__file__);old=read('hotspot-management-vm-v8.json');session=read('gpu-java-window-build-1.28.json')
    native=read('nio-initializers-build-v1.json');reference=read('nio-initializers-reference-v1.json')
    assert native['status']=='compiled_actual_pinned_net_nio_initializers' and native['nativeBindings']==NAMES
    assert reference['status']=='passed_actual_initializer_bodies_with_real_host_jni' and len(reference['cases'])==5 and reference['realHostJniFieldAccess'] and reference['invalidPageRejected']
    assert old['selected']==old['compiled']==509 and old['allVmMembersUseConsistentFeatures'] and not old['oldFeatureDisabledVmObjectsRetained']
    for report in (old,native,reference):
        for row in report['inputs']:bind(row['path'],row)
    actual=json.loads(Path(session['actualAudioRuntimeBuild']['path']).read_text());bind(session['actualAudioRuntimeBuild']['path'],session['actualAudioRuntimeBuild'])
    original_table=Path(actual['tableSource']['path']);bind(original_table,actual['tableSource'])
    original_registry=Path(actual['registrySource']['path']);bind(original_registry,actual['registrySource'])
    registry=out/'zero-builtin-registry.cpp';text=original_registry.read_text();anchor=' && strcmp(name, "JNI_OnLoad_nio")'
    assert text.count(anchor)==1 and 'strcmp(name, "JNI_OnLoad_net")' not in text
    registry.write_text(text.replace(anchor,anchor+' && strcmp(name, "JNI_OnLoad_net")'));bind(registry)
    text=original_table.read_text();start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
    pairs=re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)
    rows={name:row for row,name in pairs};assert len(rows)==4340 and not set(NAMES)&set(rows)
    declarations=[]
    for index,name in enumerate(NAMES):
        alias='nio_initializer_symbol_'+str(index)
        declarations.append('extern "C" void '+alias+'(void) __asm__("'+name+'");')
        rows[name]='{"'+name+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')},'
    table=out/'zero-builtin-table.cpp'
    table.write_text(text[:start]+'\n'.join(declarations)+'\nstatic const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[name] for name in sorted(rows))+text[end:]);bind(table)
    units=[dict(unit) for unit in old['units']];reg=next(unit for unit in units if unit['member']=='zero-builtin-registry.o')
    for unit in units:bind(unit['object']['path'],unit['object'])
    bind(old['extraCpuForwarders']['object']['path'],old['extraCpuForwarders']['object'])
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command;response=None
        if '-pie' in command or len(subprocess.list2cmdline(command))>24000:
            response=out/(name+'.rsp');args=[arg.replace('\\','/') for arg in command[1:]]
            response.write_text('\n'.join(subprocess.list2cmdline([arg]) for arg in args)+'\n');assert shlex.split(response.read_text())==args
            bind(response);execution=[command[0],'@'+str(response)]
        r=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=180)
        log=out/(name+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8')
        commands.append(dict(command=command,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=r.returncode,log=bind(log)))
        assert r.returncode==0,str(log)
        deps=[]
        for line in r.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match:deps.append(bind(match[1]))
        return r.stdout,deps
    reg_obj=out/reg['member'];cmd=list(reg['command']);cmd[cmd.index('-c')+1]=str(registry);cmd[cmd.index('-o')+1]=str(reg_obj)
    _,deps=run(cmd,'compile-enabled-registry');reg.update(source=bind(registry),object=bind(reg_obj),command=cmd,dependencies=deps,log=commands[-1]['log'],reusedEnabledCompilation=False)
    historical=read('java-management-runtime-v1.json');cmd=list(next(row['command'] for row in historical['commands'] if '-c' in row['command'] and row['command'][row['command'].index('-c')+1]==str(original_table)))
    table_obj=out/'zero-builtin-table.o';cmd[cmd.index('-c')+1]=str(table);cmd[cmd.index('-o')+1]=str(table_obj)
    run(cmd,'compile-exact-expanded-table');bind(table_obj)
    archive=out/'libhotspot-zero-management-nio.a'
    run([LLVM/'llvm-ar.exe','rcs',archive,*[unit['object']['path'] for unit in units],old['extraCpuForwarders']['object']['path']],'archive-enabled-vm')
    bind(archive)
    elf=out/'management-nio-candidate.elf';cmd=list(next(row['command'] for row in session['commands'] if '-pie' in row['command']))
    for previous,current in ((session['activeJvmArchive']['path'],str(archive)),(actual['tableObject']['path'],str(table_obj))):
        assert cmd.count(previous)==1,previous;cmd[cmd.index(previous)]=current
    cmd.insert(cmd.index(str(archive))+1,native['archive']['path']);cmd[cmd.index('-o')+1]=str(elf)
    assert '--no-undefined' in cmd and '--allow-multiple-definition' not in cmd
    for arg in cmd:
        if Path(arg).is_file():bind(arg)
    run(cmd,'strict-initializer-vm-link');bind(elf)
    disassembly,_=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=_ZN10Management17get_jmm_interfaceEi',elf],'real-jmm-interface')
    assert '20030000' in disassembly.lower() and 'lea' in disassembly
    data=elf.read_bytes();header=struct.unpack_from('<16sHHIQQQIHHHHHH',data)
    tls=[struct.unpack_from('<IIQQQQQQ',data,header[5]+i*header[9]) for i in range(header[10]) if struct.unpack_from('<I',data,header[5]+i*header[9])[0]==7]
    assert len(tls)==1 and tls[0][5]==tls[0][6]==4608 and tls[0][7]==32
    report={k:v for k,v in old.items() if k not in ('inputs','commands')}
    report.update(status='strict_linked_consistent_management_vm_candidate',outputDirectory=str(out),ancestorBuild=bind(ROOT/'artifacts/hotspot-management-vm-v8.json'),
        units=units,hotspotArchive=bind(archive),strictLink=bind(elf),registrySource=bind(registry),registryObject=bind(reg_obj),tableSource=bind(table),tableObject=bind(table_obj),
        nativeInitializationBuild=bind(ROOT/'artifacts/nio-initializers-build-v1.json'),nativeInitializationReference=bind(ROOT/'artifacts/nio-initializers-reference-v1.json'),nativeInitializationArchive=native['archive'],
        staticBindings=4347,preservedBindings=4340,addedBindings=NAMES,registryCapacity=8192,reusedEnabledObjects=508,onlyVmSourceChange='Exact net OnLoad name admitted; remaining508 enabled VM members unchanged',
        commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,
        scope='Seven actual net/NIO initializer bindings extend the existing management VM. Only registry member changed; three-module image/gate unchanged. No socket/DNS/channel I/O/mapping/TLS or console success claim.')
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],bindings=4347,report=str(target))))

if __name__=='__main__':main()
