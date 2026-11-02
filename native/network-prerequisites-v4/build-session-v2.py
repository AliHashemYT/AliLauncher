"""Build1.51 with explicit SceNet module load and setup; preserve the1.50 VM and Java payloads."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,re,shlex,subprocess,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'

def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as file:sha=hashlib.file_digest(file,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)

def main():
    target=ROOT/'artifacts/gpu-java-window-build-1.51.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/gpu-network-setup-1.51')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};verified=set();commands=[]
    def bind(path,expected=None):
        key=str(Path(path).resolve())
        if key not in verified:
            value=binding(path)
            if key in inputs:assert value==inputs[key],key
            inputs[key]=value;verified.add(key)
        if expected:assert inputs[key]==expected,key
        return inputs[key]
    def read(name):path=ROOT/'artifacts'/name;bind(path);return json.loads(path.read_text())
    bind(HERE/'build-session.py');read('dns-policy-link-option-correction-v1.json')
    bind(__file__);old=read('gpu-java-window-build-1.50.json');ref=read('network-prerequisites-reference-v4.json');rejection=read('gpu-window-console-1.50-partial.json')
    assert rejection['buildId']==old['buildId'] and rejection['cleanExitUserConfirmed'] and not rejection['userReportedCrash'] and rejection['rawSummary']['networkPrerequisites']['dns']['exceptionType']=='java.net.UnknownHostException' and rejection['rawSummary']['networkPrerequisites']['nativePrng']['result']==12 and not rejection['fullCombinedSuccess']
    assert ref['caseCount']==21 and ref['nonzeroModulePreventsNetAndDns'] and ref['nativeNetworkPoolBytes']==262144 and ref['nonzeroInitPreventsDns'] and ref['poolDestroyReturnType']=='void' and not ref['nativeNetTermCalled']
    assert ref['probeJar']==old['networkPrerequisitePayloads']['runtime/ps4-network-prerequisites.jar']
    for data in (old,ref):
        for row in data['inputs']:
            key=str(Path(row['path']).resolve())
            if key in inputs:assert inputs[key]==row,key
            else:inputs[key]=row
    for row in (ref['sessionSource'],ref['randomDeviceSource'],ref['nativeNetworkSource']):bind(row['path'],row)
    oldout=Path(old['outputDirectory']);build_id=str(uuid.uuid4());objects={};replacements={};sources=[]
    identity=out/'identity.h';identity.write_text('#define PS4JAVA_GPU_BUILD_ID "'+build_id+'"\n#define PS4JAVA_GPU_DRIVER_SHA "'+old['driverArchive']['sha256']+'"\n#define PS4JAVA_EGL_ARCHIVE_SET_SHA "'+old['eglArchiveSetSha256']+'"\n');bind(identity)
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        bind(oldout/name);(out/name).write_bytes((oldout/name).read_bytes());bind(out/name)
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);execution=command;response=None
        if '-pie' in command:
            response=out/(name+'.rsp');args=[part.replace('\\','/') for part in command[1:]];response.write_text('\n'.join(subprocess.list2cmdline([part]) for part in args)+'\n');assert shlex.split(response.read_text())==args;bind(response);execution=[command[0],'@'+str(response)]
        proc=subprocess.run(execution,env=env,capture_output=True,text=True,errors='replace',timeout=240);log=out/(name+'.log');log.write_text(proc.stdout+proc.stderr);commands.append(dict(command=command,executionCommand=execution,responseFile=bind(response) if response else None,exitCode=proc.returncode,log=bind(log)));assert proc.returncode==0,str(log)
        for line in proc.stderr.splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
    def compile_command(previous,current,obj):
        cmd=list(next(row['command'] for row in old['commands'] if '-c' in row['command'] and row['command'][row['command'].index('-c')+1]==str(previous)))
        cmd=[str(out) if value==str(oldout) else value for value in cmd]
        oldobj=cmd[cmd.index('-o')+1];cmd[cmd.index('-c')+1]=str(current);cmd[cmd.index('-o')+1]=str(obj)
        return cmd,oldobj
    network_obj=out/'network_prerequisites_session.o'
    cmd,unused=compile_command(old['bootstrapSource']['path'],HERE/'session.cpp',network_obj);run(cmd,'compile-initialized-network-session');bind(network_obj)
    replacements[old['networkPrerequisiteObject']['path']]=str(network_obj)
    for name in ('main.c','zero_bootstrap_gpu.cpp','fault.c'):
        previous=oldout/name;bind(previous);text=previous.read_text().replace('1.50','1.51').replace('v150','v151').replace(old['buildId'],build_id)
        current=out/name;current.write_text(text);bind(current);obj=out/(current.stem+'.o')
        cmd,oldobj=compile_command(previous,current,obj);run(cmd,'compile-'+current.stem);objects[name]=bind(obj);replacements[oldobj]=str(obj)
        sources.append(dict(previous=bind(previous),current=bind(current)))
    dns_obj=out/'application_dns.o';dns_source=ROOT/'native/dns-policy-v1/app_dns.cpp';dns_header=ROOT/'native/dns-policy-v1/app_dns.h';bind(dns_source);bind(dns_header)
    cmd,unused=compile_command(old['bootstrapSource']['path'],dns_source,dns_obj);run(cmd,'compile-application-dns');bind(dns_obj)
    elf=out/'gpu-initialized-network.elf';replacements[old['executable']['path']]=str(elf)
    link=list(next(row['command'] for row in old['commands'] if '-pie' in row['command']))
    for previous,current in replacements.items():assert link.count(previous)==1,previous;link[link.index(previous)]=current
    for part in link:
        if Path(part).is_file():bind(part)
    link.insert(link.index(str(network_obj))+1,str(dns_obj));link+=['--wrap=sceNetGetDnsInfo','--wrap=getaddrinfo']
    run(link,'strict-initialized-network-link');bind(elf)
    actualpath=Path(old['actualAudioRuntimeBuild']['path']);bind(actualpath,old['actualAudioRuntimeBuild']);actual=json.loads(actualpath.read_text());actual['strictLink']=bind(elf)
    actualpath=out/'initialized-network-expanded-runtime.json';actualpath.write_text(json.dumps(actual,indent=2)+'\n');bind(actualpath)
    patch=out/'network-setup-patches.json';patch.write_text(json.dumps(dict(sources=sources,componentDelta=ref['sourceDelta'],applicationDns=dict(source=bind(dns_source),header=bind(dns_header),object=bind(dns_obj),selectedServers=['192.168.1.1'],wrapOptions=['--wrap=sceNetGetDnsInfo','--wrap=getaddrinfo'])),indent=2)+'\n');bind(patch)
    result={key:value for key,value in old.items() if key not in ('inputs','commands')}
    result.update(appVersion='1.51',probe='native-java-gpu-window-v151',buildId=build_id,outputDirectory=str(out),identityHeader=bind(identity),executable=bind(elf),mainObject=objects['main.c'],bootstrapSource=bind(out/'zero_bootstrap_gpu.cpp'),sessionObjects=[bind(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[bind(dns_obj)],actualAudioRuntimeBuild=bind(actualpath),actualGlfwRuntimeBuild=bind(actualpath),classLoadLogPath=old['classLoadLogPath'].replace('v150','v151').replace(old['buildId'],build_id),classLoadLogOption=old['classLoadLogOption'].replace('v150','v151').replace(old['buildId'],build_id),networkPrerequisiteReference=bind(ROOT/'artifacts/network-prerequisites-reference-v4.json'),networkPrerequisiteSource=ref['sessionSource'],networkPrerequisiteObject=bind(network_obj),networkPrerequisitePreviousSession=bind(ROOT/'artifacts/gpu-java-window-build-1.50.json'),networkPrerequisitePatch=bind(patch),commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Preserves1.50 VM/image/4424registry and all59 runtime payloads byte-for-byte. Uses the user-selected192.168.1.1 router for application-only DNS through the unchanged SDK resolver, retains public SceNet module loading and initializes SceNet and a262144-byte pool before DNS, skips DNS on setup failure, releases the owned pool, and persists setup/random status markers. Existing Java DNS8/NativePRNG12 unchanged. Root crash cause and repair remain unverified on console; no global NetTerm, new crypto/image, TLS/account/game or performance claim.')
    for key in verified:assert binding(key)==inputs[key],key
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],report=str(target),buildId=build_id)))

if __name__=='__main__':main()
