"""Add three JNI lifecycle exports to the verified 4054-binding VM layout."""
from datetime import datetime,timezone
import importlib.util,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('b',ROOT/'native/libnio/build.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def main():
    out=Path('D:/PS4-Java-Builds/zero-java-input')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,sha=None):
        key=str(Path(path).resolve())
        if key in inputs:
            if sha is not None and inputs[key]['sha256']!=sha:raise ValueError('Conflicting input hash '+key)
            return inputs[key]
        row=b.binding(path,sha);inputs[row['path']]=row;return row
    def read(path):bind(path);return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    def run(command,name):
        cmd=list(map(str,command));bind(cmd[0]);p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':cmd,'exitCode':p.returncode,'log':str(log)})
        if p.returncode:raise ValueError('Java input runtime failed '+str(log))
        return p.stdout
    bind(__file__);prior=read(ROOT/'artifacts/openjdk-zero-glfw-candidate.json')
    reference=read(ROOT/'artifacts/glfw-java-input-reference.json');candidate=read(ROOT/'artifacts/diagnostic-1.37-candidate.json')
    if reference['status']!='passed_desktop_java_input_and_strict_linked_orbis' or reference['actualResult']!=255 or reference['checks']<30 or not reference['actualJavaCallbacksExecuted'] or reference['consoleTested']:
        raise ValueError('Actual Java input reference missing')
    for report in (prior,reference,candidate):
        for row in report['inputs']:bind(row['path'],row['sha256'])
    prefix,rest=Path(prior['tableSource']['path']).read_text().split('static const Ps4jvmBuiltinSymbol table[] = {\n',1)
    rows,suffix=rest.split('};\n',1);names=dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},',rows))
    additions=reference['newBindings']
    if len(names)!=4054 or len(set(additions))!=3 or set(additions)&set(names):raise ValueError('Unexpected JNI registry baseline')
    for i,name in enumerate(additions):
        alias='physical_input_symbol_'+str(i);prefix+='extern "C" void '+alias+'(void) __asm__("'+name+'");\n'
        names[name]='reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')'
    table=out/'zero-builtin-table.cpp';table_obj=out/'zero-builtin-table.o'
    table.write_text(prefix+'static const Ps4jvmBuiltinSymbol table[] = {\n'+''.join('  {"'+name+'", '+names[name]+'},\n' for name in sorted(names))+'};\n'+suffix)
    command=list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem=='compile-table'))
    command[command.index('-c')+1]=str(table);command[command.index('-o')+1]=str(table_obj);run(command,'compile-table')
    record=Path(candidate['directory'])/'build-commands.jsonl';bind(record)
    old=next(row for row in reversed([json.loads(line) for line in record.read_text(encoding='utf-8-sig').splitlines()]) if row['program'].endswith('ld.lld.exe'))
    command=[old['program'],*old['arguments']];elf=out/'java-input-jvm-full-link.elf';command[command.index('-o')+1]=str(elf)
    if command.count(prior['tableObject']['path'])!=1:raise ValueError('Registry table link mismatch')
    command[command.index(prior['tableObject']['path'])]=str(table_obj);command[1:1]=[row['path'] for row in reference['objects']]
    for value in command:
        if Path(value).is_file():bind(value)
    run(command,'strict-package-layout-link')
    symbols=run([b.LLVM/'llvm-nm.exe','--extern-only','--defined-only',elf],'linked-symbols')
    defined={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=3}
    if not set(names)<=defined:raise ValueError('New or preserved JNI entry missing')
    for path in (table,table_obj,elf):bind(path)
    for row in list(inputs.values()):b.binding(row['path'],row['sha256'])
    report={'schema':1,'status':'compiled_and_strict_linked_java_input_runtime','outputDirectory':str(out),'inputs':list(inputs.values()),'commands':commands,
        'baselineRuntime':b.binding(ROOT/'artifacts/openjdk-zero-glfw-candidate.json'),'reference':b.binding(ROOT/'artifacts/glfw-java-input-reference.json'),
        'tableSource':b.binding(table),'tableObject':b.binding(table_obj),'hotspotArchive':prior['hotspotArchive'],'runtimeImage':prior['runtimeImage'],
        'providerObject':prior['providerObject'],'inputObject':prior['inputObject'],'nativeGlfwArchive':prior['nativeGlfwArchive'],
        'objects':reference['objects'],'strictLink':b.binding(elf),'staticBindings':4057,'baselineBindingsPreserved':4054,
        'hotspotArchiveUnchanged':True,'preservedVmMembers':504,'fixtureJar':reference['fixtureJar'],'consoleTested':False,'physicalJavaInputVerified':False,'nativePlay':False}
    data=json.dumps(report,indent=2)+'\n';(out/'build-report.json').write_text(data);target=ROOT/'artifacts/openjdk-zero-java-input-candidate.json';target.write_text(data)
    print(json.dumps({'status':report['status'],'bindings':4057,'report':str(target)}))
if __name__=='__main__':main()
