"""Preserve the 4057-entry runtime and append three frame-session JNI exports."""
from datetime import datetime,timezone
import importlib.util,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)

def main():
    out=Path('D:/PS4-Java-Builds/zero-java-frame')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting binding '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[key]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('Frame runtime failed '+str(log))
        return p.stdout
    bind(__file__);prior=read(ROOT/'artifacts/openjdk-zero-java-input-candidate.json')
    reference=read(ROOT/'artifacts/glfw-java-frame-session-reference.json');candidate=read(ROOT/'artifacts/diagnostic-1.38-candidate.json')
    if reference['actualResult']!=31 or reference['checks']<20 or reference['consoleTested'] is not False or reference['nativePlay'] is not False:
        raise ValueError('Actual frame session reference missing')
    for report in (prior,reference,candidate):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    prefix,rest=Path(prior['tableSource']['path']).read_text().split('static const Ps4jvmBuiltinSymbol table[] = {\n',1)
    rows,suffix=rest.split('};\n',1);names=dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},',rows));baseline=dict(names)
    additions=reference['newBindings']
    expected={'Java_org_lwjgl_glfw_Ps4JavaFrame_'+name for name in ('installHooks','closeDevices','metric')}
    if len(names)!=4057 or set(additions)!=expected or set(additions)&set(names):raise ValueError('Unexpected frame JNI baseline')
    for i,name in enumerate(additions):
        alias='frame_symbol_'+str(i);prefix+='extern "C" void '+alias+'(void) __asm__("'+name+'");\n'
        names[name]='reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')'
    if any(names[name]!=value for name,value in baseline.items()):raise ValueError('Changed historical JNI entry')
    table=out/'zero-builtin-table.cpp';obj=out/'zero-builtin-table.o'
    table.write_text(prefix+'static const Ps4jvmBuiltinSymbol table[] = {\n'+''.join('  {"'+name+'", '+names[name]+'},\n' for name in sorted(names))+'};\n'+suffix)
    cmd=list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem=='compile-table'))
    cmd[cmd.index('-c')+1]=str(table);cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-table')
    record=Path(candidate['directory'])/'build-commands.jsonl';bind(record)
    old=next(row for row in reversed([json.loads(line) for line in record.read_text(encoding='utf-8-sig').splitlines()]) if row['program'].endswith('ld.lld.exe'))
    cmd=[old['program'],*old['arguments']];elf=out/'java-frame-jvm-full-link.elf';cmd[cmd.index('-o')+1]=str(elf)
    if cmd.count(prior['tableObject']['path'])!=1:raise ValueError('Wrong linked frame registry')
    cmd[cmd.index(prior['tableObject']['path'])]=str(obj);cmd[1:1]=[row['path'] for row in reference['objects']]
    for arg in cmd:
        if Path(arg).is_file():bind(arg)
    run(cmd,'strict-package-layout-link')
    symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',elf],'linked-symbols')
    defined={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=3}
    if not set(names)<=defined:raise ValueError('Missing preserved or frame JNI entry')
    for path in (table,obj,elf):bind(path)
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_and_strict_linked_java_frame_runtime','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'baselineRuntime':b.binding(ROOT/'artifacts/openjdk-zero-java-input-candidate.json'),'reference':b.binding(ROOT/'artifacts/glfw-java-frame-session-reference.json'),
        'tableSource':b.binding(table),'tableObject':b.binding(obj),'hotspotArchive':prior['hotspotArchive'],'runtimeImage':prior['runtimeImage'],
        'providerObject':prior['providerObject'],'inputObject':prior['inputObject'],'nativeGlfwArchive':prior['nativeGlfwArchive'],
        'objects':reference['objects'],'strictLink':b.binding(elf),'staticBindings':4060,'baselineBindingsPreserved':4057,
        'hotspotArchiveUnchanged':True,'preservedVmMembers':504,'fixtureJar':reference['fixtureJar'],
        'consoleTested':False,'videoOutPresented':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/openjdk-zero-java-frame-candidate.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'bindings':4060,'report':str(target)}))

if __name__=='__main__':main()
