"""Run the actual private resolver with capacity, rejection and concurrent lookup cases."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).parent
def binding(p,expected=None):
    p=Path(p).resolve();s=hashlib.sha256(p.read_bytes()).hexdigest()
    if expected is not None and s!=expected:raise ValueError('Changed registry input '+str(p))
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':s}
def main():
    reportPath=ROOT/'artifacts/openal-embedded-runtime-build.json';build=json.loads(reportPath.read_text());assert build.get('staticBindings')==4279 and build.get('baselineBindingsPreserved')==4276 and build.get('preservedVmMembers')==503
    inputs=[binding(__file__),binding(reportPath),binding(HERE/'registry_reference.cpp')]
    for key in ('registrySource','registryObject','tableSource','tableObject','hotspotArchive'):inputs.append(binding(build[key]['path'],build[key]['sha256']))
    names=re.findall(r'\{"([^"\n]+)", [^\n]+\},',Path(build['tableSource']['path']).read_text());assert len(names)==4279 and names==sorted(set(names))
    out=Path('D:/PS4-Java-Builds/openal-embedded-registry-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';jdk=ROOT/'.deps/jdk-17.0.16+8';pinned=ROOT/'.deps/openjdk17-bsd';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');commands=[]
    def run(command,name):
        command=list(map(str,command));inputs.append(binding(command[0]));p=subprocess.run(command,env=env,capture_output=True,text=True,timeout=90);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode,'log':binding(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    includes=[ROOT/'native/openjdk',jdk/'include',jdk/'include/win32',pinned/'src/java.base/share/native/libjava',pinned/'src/java.base/windows/native/libjava',pinned/'src/hotspot/share/include',pinned/'src/hotspot/os/windows/include']
    for p in [ROOT/'native/openjdk/orbis_builtin_java.h',jdk/'include/jni.h',jdk/'include/win32/jni_md.h',pinned/'src/java.base/share/native/libjava/jni_util.h']:inputs.append(binding(p))
    exe=out/'registry-reference.exe';run([llvm/'clang++.exe','-std=c++17','-O2','-static',*[x for p in includes for x in ('-I',p)],build['registrySource']['path'],HERE/'registry_reference.cpp','-lwinpthread','-o',exe],'compile-production-registry-reference');inputs.append(binding(exe));cases=[]
    for count in [3,4096,4276,4279,8192]:
        output=run([exe,count],'case-'+str(count));match=re.fullmatch(r'OPENAL_REGISTRY_REFERENCE_PASS entries=(\d+) checks=(\d+) concurrentLookups=(\d+)\n?',output);assert match and int(match[1])==count
        cases.append({'entries':count,'checks':int(match[2]),'concurrentLookups':int(match[3])})
    for row in inputs:assert binding(row['path'])==row
    report={'schema':1,'status':'passed_production_openal_registry_reference','outputDirectory':str(out),'inputs':inputs,'commands':commands,'cases':cases,'checks':sum(x['checks'] for x in cases),'productionRegistryExecuted':True,'functionAddressesInjected':True,'actualTargetJniExecuted':False,'staticBindingsVerified':4279,'baselineBindingsPreserved':4276,'preservedVmMembers':503,'registryCapacity':8192,'consoleTested':False,'embeddedJavaOpenALExecuted':False,'audibleToneConfirmed':False,'nativePlay':False,'scope':'Production private resolver with actual capacity boundaries, rejected names/handles/publication replacements, all table lookups and four real concurrent threads. Addresses are injected and never called; no target JVM/audio result.'}
    p=ROOT/'artifacts/openal-embedded-registry-reference.json';p.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(p.read_bytes());print(json.dumps({'status':report['status'],'checks':report['checks'],'report':str(p)}))
if __name__=='__main__':main()
