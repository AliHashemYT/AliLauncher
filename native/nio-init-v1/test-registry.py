"""Execute the production expanded registry with injected, uncalled addresses."""
from datetime import datetime, timezone
import json, os, re, subprocess
from pathlib import Path
from build import ROOT, LLVM, binding


def main():
    target=ROOT/'artifacts/nio-initializers-registry-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-initializers-registry-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(path,row=None):
        value=binding(path)
        if row:assert value==row,str(path)
        inputs[value['path']]=value;return value
    bind(__file__)
    path=ROOT/'artifacts/hotspot-nio-init-v1.json';bind(path);runtime=json.loads(path.read_text())
    oldpath=ROOT/'artifacts/java-management-runtime-v1.json';bind(oldpath);old=json.loads(oldpath.read_text())
    for report in (runtime,old):
        for key in ('registrySource','tableSource'):bind(report[key]['path'],report[key])
    anchor=' && strcmp(name, "JNI_OnLoad_nio")'
    assert Path(runtime['registrySource']['path']).read_text()==Path(old['registrySource']['path']).read_text().replace(anchor,anchor+' && strcmp(name, "JNI_OnLoad_net")')
    def rows(text):
        result=dict((name,row) for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text,re.M))
        return result
    original=rows(Path(old['tableSource']['path']).read_text());current=rows(Path(runtime['tableSource']['path']).read_text())
    assert len(original)==4340 and len(current)==4347 and all(current[name]==row for name,row in original.items())
    assert sorted(set(current)-set(original))==sorted(runtime['addedBindings'])
    source=ROOT/'native/lwjgl/openal/embedded/registry_reference.cpp';bind(source)
    fixture=out/'registry_reference.cpp'
    fixture.write_text(source.read_text().replace('"JNI_OnLoad_openal"','"JNI_OnLoad_net_wrong"').replace('lwjgl_openal','net').replace('openal','net').replace('OPENAL','NIO'))
    bind(fixture)
    jdk=ROOT/'.deps/jdk-17.0.16+8';jdk_source=ROOT/'.deps/openjdk17-bsd'
    includes=[ROOT/'native/openjdk',jdk/'include',jdk/'include/win32',jdk_source/'src/java.base/share/native/libjava',jdk_source/'src/java.base/windows/native/libjava',jdk_source/'src/hotspot/share/include',jdk_source/'src/hotspot/os/windows/include']
    exe=out/'registry-reference.exe'
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);p=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=120)
        log=out/(name+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=command,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log)
        return p.stdout
    run([LLVM/'clang++.exe','-std=c++17','-O2','-static',*[arg for inc in includes for arg in ('-I',inc)],runtime['registrySource']['path'],fixture,'-H','-lwinpthread','-o',exe],'compile-production-registry')
    # Record the compiler's actual header closure, including real host JNI headers.
    for line in Path(commands[-1]['log']['path']).read_text().splitlines():
        match=re.fullmatch(r'\.+ (.+)',line)
        if match:bind(match[1])
    bind(exe);cases=[]
    for count in (3,4096,4347,8192):
        result=run([exe,count],'registry-'+str(count));match=re.fullmatch(r'NIO_REGISTRY_REFERENCE_PASS entries=(\d+) checks=(\d+) concurrentLookups=(\d+)\n?',result)
        assert match and int(match[1])==count and int(match[3])==256
        cases.append(dict(entries=count,checks=int(match[2]),concurrentLookups=int(match[3])))
    report=dict(schema=1,status='passed_actual_nio_registry_with_injected_uncalled_addresses',runtimeCandidate=bind(path),cases=cases,checks=sum(c['checks'] for c in cases),preservedTableRows=4340,addedTableRows=7,netOnLoadAdmissionOnly=True,addressesCalled=False,consoleTested=False,nativePlay=False,commands=commands,inputs=list(inputs.values()),scope='Actual production registry on PC: exact net name admission, invalid names, duplicates, capacity, publication and four-thread lookup. All historical table rows preserved. Addresses injected and never called; not console native initialization.')
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');(out/'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'],checks=report['checks'],report=str(target))))


if __name__=='__main__':main()
