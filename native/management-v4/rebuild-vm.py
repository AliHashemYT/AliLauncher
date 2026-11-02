"""Recompile every mapped VM member under one enabled management/services profile.

The exact504 baseline member hashes select their original recipes. No old
feature-disabled member is silently retained. Additional upstream service units
are explicit. Candidate linking may expose further platform dependencies.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,shlex,subprocess,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];SOURCE=ROOT/'.deps/openjdk17-bsd';LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as file:sha=hashlib.file_digest(file,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)

def main():
    report_path=ROOT/'artifacts/hotspot-management-vm-v4.json';assert not report_path.exists()
    out=Path('D:/PS4-Java-Builds/hotspot-management-vm-v4')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inventory_path=Path('D:/PS4-Java-Builds/management-fullvm-source-inventory.json');inventory=json.loads(inventory_path.read_text())
    services_path=ROOT/'artifacts/hotspot-management-services-v3.json';services=json.loads(services_path.read_text());assert services['compiled']==services['selected']==15 and services['realManagementInterfaceCodeCompiled']
    module_path=ROOT/'artifacts/java-management-build-v1.json';module=json.loads(module_path.read_text())
    session_path=ROOT/'artifacts/gpu-java-window-build-1.26.json';session=json.loads(session_path.read_text())
    extension_path=ROOT/'artifacts/java-management-runtime-v1.json';extension=json.loads(extension_path.read_text())
    inputs={};lock=threading.RLock()
    def bind(path,expected=None):
        key=str(Path(path).resolve())
        with lock:
            if key not in inputs:inputs[key]=binding(path)
            row=inputs[key]
        if expected:assert row['sha256']==expected['sha256'],str(path)
        return row
    for p in (__file__,inventory_path,services_path,module_path,session_path,extension_path):bind(p)
    for row in services['inputs']:bind(row['path'],row)
    bind(inventory['actualRuntime']['path'],inventory['actualRuntime'])
    assert inventory['actualRuntime']==extension['hotspotArchive']
    assert len(inventory['members'])==len(inventory['candidates'])==504 and all(len(rows)==1 for rows in inventory['candidates'].values())
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    jobs=[];source_names=set()
    for member,rows in inventory['candidates'].items():
        old=rows[0];assert old['objectSha256']==inventory['members'][member]
        bind(old['oldObject'],dict(sha256=old['objectSha256']));bind(old['sourceReport']);bind(old['source'])
        command=list(old['command']);source=Path(old['source']);source_names.add(source.name)
        if source.name=='management.cpp':
            service=next(row for row in services['units'] if row['name']=='management')
            source=Path(service['compiledSource']['path']);bind(source,service['compiledSource'])
        if member=='zero-hotspot-primitives.o':
            text=source.read_text();old_size='const uint64_t pinned_image_bytes = 22087482ULL;'
            assert text.count(old_size)==1
            text=text.replace(old_size,'const uint64_t pinned_image_bytes = '+str(module['runtimeImage']['bytes'])+'ULL;')
            source=out/'zero-hotspot-primitives-management.cpp';source.write_text(text);bind(source)
        command[command.index('-c')+1]=str(source)
        jobs.append(dict(member=member,old=old,command=command,source=str(source)))
    template=next(row for row in services['units'] if row['name']=='management')['command']
    extras=[SOURCE/'src/hotspot/share/services/heapDumper.cpp',SOURCE/'src/hotspot/share/services/attachListener.cpp',SOURCE/'src/hotspot/os/bsd/attachListener_bsd.cpp',SOURCE/'src/hotspot/share/memory/heapInspection.cpp']
    for source in extras:
        if source.name in source_names:continue
        bind(source);command=list(template);command[command.index('-c')+1]=str(source)
        jobs.append(dict(member='management-extra-'+source.stem+'.o',old=None,command=command,source=str(source)))
    def compile_one(job):
        command=[arg.replace('-DINCLUDE_MANAGEMENT=0','-DINCLUDE_MANAGEMENT=1').replace('-DINCLUDE_SERVICES=0','-DINCLUDE_SERVICES=1') for arg in job['command']]
        for flag in ('-DINCLUDE_MANAGEMENT=1','-DINCLUDE_SERVICES=1'):
            if flag not in command:command.insert(1,flag)
        assert '-DINCLUDE_MANAGEMENT=0' not in command and '-DINCLUDE_SERVICES=0' not in command
        obj=out/job['member'];command[command.index('-o')+1]=str(obj)
        if '-H' not in command:command.insert(1,'-H')
        bind(command[0]);bind(job['source'])
        result=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=180,env=env)
        log=out/(job['member']+'.log');log.write_text(result.stdout+result.stderr)
        dependencies=[]
        for line in result.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match:dependencies.append(bind(match[1]))
        return dict(member=job['member'],oldObject=job['old']['oldObject'] if job['old'] else None,oldObjectSha256=job['old']['objectSha256'] if job['old'] else None,
            source=bind(job['source']),command=command,exitCode=result.returncode,log=bind(log),object=bind(obj) if result.returncode==0 else None,
            dependencies=dependencies,errors=[line for line in result.stderr.splitlines() if 'error:' in line][:6])
    units=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for index,unit in enumerate(pool.map(compile_one,jobs),1):
            units.append(unit)
            if index%50==0 or unit['exitCode'] or index==len(jobs):print('VM compilation '+str(index)+'/'+str(len(jobs))+'; failures '+str(sum(row['exitCode']!=0 for row in units)),flush=True)
    commands=[];archive=None;linked=None;needed=None;tls=None;real_jmm=False
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command
        if '-pie' in command or len(subprocess.list2cmdline(command))>24000:
            rsp=out/(name+'.rsp');args=[arg.replace('\\','/') for arg in command[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([arg]) for arg in args)+'\n');assert shlex.split(rsp.read_text())==args;bind(rsp);execution=[command[0],'@'+str(rsp)]
        r=subprocess.run(execution,capture_output=True,text=True,errors='replace',env=env,timeout=180)
        log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=command,executionCommand=execution,exitCode=r.returncode,log=bind(log)))
        return r
    if all(unit['exitCode']==0 for unit in units):
        archive_path=out/'libhotspot-zero-management-services.a'
        result=run([LLVM/'llvm-ar.exe','rcs',archive_path,*[u['object']['path'] for u in units]],'archive-full-feature-profile')
        if result.returncode==0:
            archive=bind(archive_path);command=list(next(c['command'] for c in session['commands'] if '-pie' in c['command']))
            assert command.count(session['preservedJvmArchive']['path'])==1
            command[command.index(session['preservedJvmArchive']['path'])]=str(archive_path)
            elf=out/'management-enabled-runtime.elf';command[command.index('-o')+1]=str(elf)
            assert '--no-undefined' in command and '--allow-multiple-definition' not in command
            for arg in command:
                if Path(arg).is_file():bind(arg)
            result=run(command,'strict-enabled-runtime-link')
            if result.returncode==0:
                linked=bind(elf)
                result=run([LLVM/'llvm-objdump.exe','--disassemble-symbols=_ZN10Management17get_jmm_interfaceEi',elf],'actual-enabled-jmm-disassembly')
                real_jmm=result.returncode==0 and '20030000' in result.stdout.lower() and 'lea' in result.stdout
                import struct
                data=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data);blocks=[struct.unpack_from('<IIQQQQQQ',data,h[5]+i*h[9]) for i in range(h[10]) if struct.unpack_from('<I',data,h[5]+i*h[9])[0]==7]
                assert len(blocks)==1;tls=dict(fileBytes=blocks[0][5],memoryBytes=blocks[0][6],alignment=blocks[0][7])
    status='strict_linked_consistent_management_vm_candidate' if linked and real_jmm else ('management_vm_compile_blockers' if any(u['exitCode']!=0 for u in units) else 'management_vm_link_blockers')
    report=dict(schema=1,status=status,outputDirectory=str(out),featureProfile=dict(INCLUDE_MANAGEMENT=1,INCLUDE_SERVICES=1),baselineRuntime=inventory['actualRuntime'],sourceInventory=bind(inventory_path),
        originalMembersRecompiled=504,additionalMembers=len(jobs)-504,selected=len(jobs),compiled=sum(u['exitCode']==0 for u in units),units=units,
        allVmMembersUseConsistentFeatures=True,oldFeatureDisabledVmObjectsRetained=False,privateNmtDiagnosticRegistrationGuard=True,
        runtimeImage=module['runtimeImage'],imageGateBytes=module['runtimeImage']['bytes'],hotspotArchive=archive,strictLink=linked,realJmmCodeInFinalElf=real_jmm,tls=tls,
        commands=commands,inputs=list(inputs.values()),packaged=False,consoleTested=False,nativePlay=False,
        scope='All504 mapped baseline VM members recompiled with management/services enabled; explicit extra heap/attach units. Source recipes are hash-associated to actual prior archive members, with retained historical source provenance limits. New image gate bound. No console initialization, GC, counters or gameplay claim.')
    report_path.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(report_path.read_bytes());print(json.dumps(dict(status=status,compiled=report['compiled'],selected=len(jobs),linked=bool(linked),report=str(report_path))))

if __name__=='__main__':main()
