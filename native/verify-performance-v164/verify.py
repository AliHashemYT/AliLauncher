"""Read-only independent integration review; writes only new verification receipts."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,re,subprocess,os

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
TARGET=ROOT/'artifacts/performance-session-independent-review-v164-v1.json'
assert not TARGET.exists(), 'Preserve completed verification receipts'
OUT=HERE/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
OUT.mkdir()
inputs={}
def bind(path,expected=None):
    p=Path(path).resolve()
    row={'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    if expected is not None: assert row==expected,(p,row,expected)
    if str(p) in inputs: assert inputs[str(p)]==row,p
    inputs[str(p)]=row
    return row
def read(name):
    path=ROOT/'artifacts'/name
    bind(path)
    return json.loads(path.read_text())
def text(path):
    bind(path)
    return Path(path).read_text()

r=read('gpu-java-window-build-1.64.json')
input_rows={os.path.normcase(os.path.abspath(v['path'])):v for v in r['inputs']}
old=read('gpu-java-window-build-1.63-safe.json')
observer=read('minecraft-world-observer-reference-v2.json')
delivery=read('minecraft-pregen-world-delivery-v1.json')
out=Path(r['outputDirectory'])
assert r['buildId']=='5d69b3be-f47b-4aae-b16a-825d25f768ce'
main=text(out/'main.c');bootstrap=text(out/'zero_bootstrap_gpu.cpp');header=text(out/'minecraft_inputs.h')
policy=text(observer['policySource']['path']);bridge=text(observer['bridgeSource']['path'])
previous_bridge=text(ROOT/'native/minecraft-interactive-v1/v2/RealMinecraftStart.java')
checks=[]
def ok(name,condition):
    assert condition,name
    checks.append(name)

ok('candidate explicitly selects bounded world-diagnostic JVM mode',
   '-Dps4java.launch.mode=world-diagnostic' in bootstrap and '-Dps4java.world.diagnostic.seconds=180' in bootstrap)
ok('interactive Java policy has no elapsed-time stop',
   'diagnostic=mode.equals("world-diagnostic")' in policy and 'if (!diagnostic) return Action.NONE;' in policy)
ok('diagnostic recovery records durable reason and explicit exit124',
   'deliberate_isolated_world_diagnostic_recovery' in main and 'recovery_exit=124' in main and
   'fsync(fileno(recovery))' in main and 'else code=recovery_exit?recovery_exit:ETIMEDOUT' in main)
ok('benchmark guard executes before official game bridge',
   bootstrap.index('ps4java_performance_benchmarks(env,stage)') < bootstrap.index('r->code=ps4java_mc_java(env,stage'))
ok('processor cap obtained on intended worker before JVM creation',
   bootstrap.index('ps4java_performance_processor_count()') < bootstrap.index('JavaVMOption options[]') and
   '{processor_option,nullptr}' in bootstrap and '-XX:ActiveProcessorCount=1' not in bootstrap)
config=next(v for v in r['minecraftPreflightFiles'] if v['path'].endswith('/launch.properties'))
previous_config=next(v for v in old['minecraftPreflightFiles'] if v['path'].endswith('/launch.properties'))
new_config=text(config['local']['path']);old_config=text(previous_config['local']['path'])
ok('configuration changes only isolated gameDir',
   re.sub(r'^gameDir=.*$', 'gameDir=ISOLATED',new_config,flags=re.M)==
   re.sub(r'^gameDir=.*$', 'gameDir=ISOLATED',old_config,flags=re.M))
ok('delivered isolated configuration is the exact bridge invocation and header preflight',
   config['path']==delivery['remoteConfig']==r['worldDiagnosticRemoteConfig'] and
   'gameDir='+delivery['remoteGameDir'] in new_config and config['path'] in bootstrap and header.count(config['path'])==2 and
   config['local']['sha256'] in header and str(config['local']['bytes'])+'ULL' in header)
def extract_arguments(source):
    return source.split('String[] arguments = {',1)[1].split('};',1)[0]
def extract_provider(source):
    return source.split('private static AutoCloseable openGlProvider',1)[1].split('public static int run',1)[0]
ok('official game arguments and original restrictions unchanged',extract_arguments(bridge)==extract_arguments(previous_bridge))
ok('original GLFW OpenGL provider ownership implementation unchanged',extract_provider(bridge)==extract_provider(previous_bridge))
client=next(v for v in r['minecraftPreflightFiles'] if v['path'].endswith('/minecraft-1.20.1-client.jar'))
old_client=next(v for v in old['minecraftPreflightFiles'] if v['path']==client['path'])
ok('signed client exact preflight retained',client==old_client)
old_preflights={v['path']:v for v in old['minecraftPreflightFiles']}
ok('all other game library and asset preflights retained',all(
   v==old_preflights[v['path']] for v in r['minecraftPreflightFiles']
   if v['path'] not in (config['path'],'/app0/runtime/ps4-real-minecraft-launch.jar')))
for remote,row in r['worldDiagnosticPayloads'].items():
    bind(row['path'],row)
    ok('payload classpath and exact size/hash preflight: '+remote,
       ':/app0/'+remote+'"' in bootstrap or ':/app0/'+remote+':' in bootstrap)
    ok('payload explicit check_file: '+remote,
       'check_file("/app0/'+remote+'",'+str(row['bytes'])+',"'+row['sha256']+'"' in bootstrap)
for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c','telemetry.c','identity.h','minecraft_inputs.h'):
    p=out/name
    expected=input_rows[os.path.normcase(os.path.abspath(p))]
    bind(p,expected)
for source in ('build.py','benchmarks.cpp','recovery.c','PerformanceBenchmarkCapture.java'):
    p=ROOT/'native/performance-session-v164'/source
    expected=input_rows[os.path.normcase(os.path.abspath(p))]
    bind(p,expected)
link=next(v['command'] for v in r['commands'] if '-pie' in v['command'])
for row in r['worldDiagnosticNewObjects']:
    bind(row['path'],row)
    ok('new target object occurs once in strict link: '+Path(row['path']).name,link.count(row['path'])==1)
ok('exact selected JVM archive occurs once in strict link',link.count(r['activeJvmArchive']['path'])==1)
bind(r['executable']['path'],r['executable'])
compiler=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
jni=ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include'
jni_md=ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include'
for p in (compiler,jni/'jni.h',jni_md/'jni_md.h',HERE/'verify.cpp',Path(__file__)):
    bind(p)
exe=OUT/'verify.exe'
command=[str(compiler),'-std=c++17','-O2','-Wall','-Wextra','-I',str(jni),'-I',str(jni_md),str(HERE/'verify.cpp'),'-o',str(exe)]
result=subprocess.run(command,capture_output=True,text=True,timeout=120)
log=OUT/'compile.log';log.write_text(result.stdout+result.stderr)
assert result.returncode==0,log
run=subprocess.run([str(exe)],capture_output=True,text=True,timeout=30)
runlog=OUT/'test.log';runlog.write_text(run.stdout+run.stderr)
assert run.returncode==0,runlog
match=re.search(r'VERIFY_PERFORMANCE_V164 cases=(\d+) assertions=(\d+) failures=(\d+)',run.stdout)
assert match and match[3]=='0'
receipt={'schema':'performance-session-independent-review-v164-v1','buildId':r['buildId'],
 'targetBuild':bind(ROOT/'artifacts/gpu-java-window-build-1.64.json'),
 'targetExecutable':r['executable'],'hostMockTest':{'cases':int(match[1]),'assertions':int(match[2]),'failures':0,
 'actualJniHeader':bind(jni/'jni.h'),'compileCommand':command,'compileLog':bind(log),'testLog':bind(runlog),'executable':bind(exe)},
 'staticIntegrationChecks':checks,'seriousBlockersFound':[],
 'coverage':'Actual production benchmarks.cpp and recovery.c included unchanged. Fake actual JNIEnv function table and native output sinks; all22 JNI call failure points, success/budget, integrity failures, I/O failures, flag-read mismatches; recovery exact threshold/regression tests. Static checks inspect actual compiled main/bootstrap/config/header and strict link.',
 'limits':'Host fake-JNI tests and read-only source/binding checks do not establish PS4 runtime execution, gameplay correctness, or a performance improvement.',
 'originalWorldsTouched':False,'remoteActions':False,'inputs':list(inputs.values())}
for row in list(inputs.values()):bind(row['path'],row)
TARGET.write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'report':str(TARGET),'cases':int(match[1]),'assertions':int(match[2]),'staticChecks':len(checks),'seriousBlockers':0}))
