"""Additive gameplay candidate: datagram closure, console display and bounded telemetry."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, re, shlex, subprocess, uuid
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'; JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def bind(p):
    p=Path(p).resolve()
    with p.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def checked(row):
    assert bind(row['path'])==row,'Changed input '+row['path']; return Path(row['path'])
def edit(t,a,b):
    assert t.count(a)==1,(a,t.count(a)); return t.replace(a,b)

def main():
    report=ROOT/'artifacts/minecraft-c1-build-1.75-v3.json'; assert not report.exists()
    bp=ROOT/'artifacts/minecraft-c1-build-1.74-v1.json'; base=json.loads(bp.read_text()); previous=Path(base['outputDirectory'])
    out=Path('D:/PS4-Java-Builds/minecraft-c1-1.75')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ'); out.mkdir(parents=True)
    build=str(uuid.uuid4()); commands=[]; sources=[]; objects=dict(base['objects']); replacement={}
    env=dict(os.environ); env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    for key in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'): env.pop(key,None)
    ancestors=[base]+[json.loads((ROOT/'artifacts'/name).read_text()) for name in ['minecraft-c1-build-1.73-v1.json','minecraft-c1-build-1.72-v2.json','minecraft-c1-build-1.71-v1.json']]
    def run(c,label):
        c=list(map(str,c)); actual=c
        if '-pie' in c:
            args=[x.replace('\\','/') for x in c[1:]]; rsp=out/(label+'.rsp'); rsp.write_text('\n'.join(subprocess.list2cmdline([x]) for x in args)+'\n'); assert shlex.split(rsp.read_text())==args; actual=[c[0],'@'+str(rsp)]
        p=subprocess.run(actual,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=600)
        log=out/(label+'.log'); log.write_text(p.stdout+p.stderr); commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert not p.returncode,str(log); print(label+' passed',flush=True); return p.stdout
    def template(name):
        for a in ancestors:
            for c in a['commands']:
                if '-c' in c['command'] and Path(c['command'][c['command'].index('-c')+1]).name==name: return list(c['command'])
        raise AssertionError('Missing exact ancestor template '+name)
    def compile(source,name,command=None):
        c=list(command or template(source.name)); c[1:1]=['-I',str(out),'-I',str(HERE),'-I',str(ROOT/'native/minecraft-world-v1'),'-I',str(ROOT/'native/minecraft-interactive-v1')]
        c[c.index('-c')+1]=str(source); obj=out/(name+'.o'); c[c.index('-o')+1]=str(obj); run(c,'compile-'+name); sources.append(bind(source)); return bind(obj)
    def transform(t): return t.replace(base['buildId'],build).replace('v174','v175').replace('1.74','1.75')
    java=[]
    for row in base['javaSources']:
        origin=checked(row); changed=HERE/origin.name; dest=out/origin.name
        dest.write_text((changed if changed.exists() else origin).read_text()); java.append(dest)
    jmods=Path(json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text())['outputDirectory'])/'jmods'
    classes=out/'bridge-classes'; run([JDK/'javac.exe','--system','none','--module-path',jmods,'--add-modules','java.management','-XDstringConcat=inline','-d',classes,*java],'javac-observer')
    jar=out/'ps4-real-minecraft-launch.jar'; run([JDK/'jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'jar-observer'); bridge=bind(jar)
    for name in ('identity.h','minecraft_inputs.h','zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        t=transform((previous/name).read_text())
        if name=='minecraft_inputs.h': t=edit(t,str(base['observerJar']['bytes'])+'ULL',str(bridge['bytes'])+'ULL'); t=edit(t,base['observerJar']['sha256'],bridge['sha256'])
        (out/name).write_text(t)
    # Version-bearing harness units retain the working worker startup/exit logic.
    for row in base['sources']:
        origin=checked(row)
        if origin.suffix not in ('.c','.cpp'): continue
        text=origin.read_text()
        if origin.name=='runtime_v2.c': text=(HERE/'runtime_v2.c').read_text()
        elif not any(x in text for x in ('identity.h','v174','1.74',base['buildId'])): sources.append(row); continue
        text=transform(text)
        if origin.name=='game_status.cpp':
            text='extern "C" void ps4java_io_phase(int);\n'+text
            needle='extern "C" int ps4java_c1_game_register(JNIEnv* env) {'
            text=edit(text,needle,'static void JNICALL phase(JNIEnv*,jclass,jint value){ps4java_io_phase(value);}\n'+needle)
            text=edit(text,'  JNINativeMethod method={const_cast<char*>("snapshot"),const_cast<char*>("(Ljava/lang/Class;)Ljava/lang/String;"),reinterpret_cast<void*>(&snapshot)};', '  JNINativeMethod method[]={{const_cast<char*>("snapshot"),const_cast<char*>("(Ljava/lang/Class;)Ljava/lang/String;"),reinterpret_cast<void*>(&snapshot)},{const_cast<char*>("phase"),const_cast<char*>("(I)V"),reinterpret_cast<void*>(&phase)}};')
            text=edit(text,'env->RegisterNatives(klass,&method,1)','env->RegisterNatives(klass,method,2)')
        generated=out/origin.name; generated.write_text(text); cmd=template(origin.name); old=cmd[cmd.index('-o')+1]; obj=compile(generated,origin.stem,cmd); replacement[old]=obj['path']
        keys=[k for k,v in objects.items() if v['path']==old]; assert len(keys)==1,(old,keys); objects[keys[0]]=obj
    # Budget JSON is generated by the existing independent ten-second telemetry.
    t=(ROOT/'native/minecraft-c1-v172/budget.cpp').read_text()
    t='extern "C" {void ps4java_display_json(FILE*);void ps4java_fps_json(FILE*);void ps4java_io_json(FILE*);void ps4java_native_heap_json(FILE*);void ps4java_output_status_json(FILE*);}\n'+t
    t='#include <stdio.h>\n'+t
    t=edit(t,'ps4java_gpu_budget_json(out);errno=saved;','ps4java_gpu_budget_json(out);ps4java_display_json(out);ps4java_fps_json(out);ps4java_io_json(out);ps4java_native_heap_json(out);ps4java_output_status_json(out);errno=saved;')
    t+='''
extern "C" int ps4java_resolution_admit(int w,int h){
 if(w==1280&&h==720)return 0;
 if(!((w==1600&&h==900)||(w==1920&&h==1080)))return EINVAL;
 Ps4jvmPoolReport p={};int e=ps4jvm_pool_probe(&p);
 if(e||!p.canaries_intact)return EPROTO;
 return p.flexible_available>=64ULL*1048576&&p.direct_largest_bytes>=256ULL*1048576?0:ENOMEM;
}
'''
    budget=out/'budget.cpp'; budget.write_text(t); objects['budget']=compile(budget,'budget',template('budget.cpp')); replacement[base['objects']['budget']['path']]=objects['budget']['path']
    for name in ('fps','native_heap','io_profile','output_status'): objects[name]=compile(HERE/(name+'.c'),name,template('main.c'))
    # The actual wrapper, not a second path that would leave gameplay unchanged.
    frame=compile(HERE/'frame_hooks.c','frame_hooks',template('main.c')); objects['frame_hooks']=frame
    # Add all thirty JNI symbols to the actual builtin resolver, before class init.
    lanp=ROOT/'artifacts/lan-native-build-1.75-v3.json'; lan=json.loads(lanp.read_text()); checked(lan['archive'])
    oldtable=checked(lan['baselineTable']); text=oldtable.read_text(); start=text.index('static const Ps4jvmBuiltinSymbol table[] = {'); end=text.index('\n};',start)
    rows={n:r for r,n in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)}; old_count=len(rows); declarations=[]
    for i,name in enumerate(lan['nativeBindings']):
        assert name not in rows; alias='lan_symbol_'+str(i); declarations.append('extern "C" void '+alias+'(void) __asm__("'+name+'");'); rows[name]='{"'+name+'", reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')},'
    table=out/'zero-builtin-table.cpp'; table.write_text(text[:start]+'\n'.join(declarations)+'\nstatic const Ps4jvmBuiltinSymbol table[] = {\n'+'\n'.join('  '+rows[n] for n in sorted(rows))+text[end:])
    objects['registry']=compile(table,'zero-builtin-table',template('zero-builtin-table.cpp'))
    # Relink the observer hash guard without otherwise changing the session adapter.
    session_source=ROOT/'native/minecraft-interactive-v1/session.cpp'; objects['session']=compile(session_source,'session',template('session.cpp')); replacement[base['objects']['session']['path']]=objects['session']['path']
    displayp=ROOT/'artifacts/display-native-1.75-v3.json'; display=json.loads(displayp.read_text()); checked(display['archive'])
    link=list(next(c['command'] for c in base['commands'] if '-pie' in c['command']))
    for old,new in replacement.items(): assert link.count(old)==1,old; link[link.index(old)]=new
    objects['video_trace']=compile(HERE/'video_trace_v3.c','video_trace',template('main.c'))
    oldvideo=next(x for x in link if x.endswith('video_trace.c.o'));link[link.index(oldvideo)]=objects['video_trace']['path']
    oldframe=next(x for x in link if x.endswith('frame_hooks.o')); link[link.index(oldframe)]=frame['path']
    old_registry=next(x for x in link if x.endswith('zero-builtin-table.o')); link[link.index(old_registry)]=objects['registry']['path']
    assert link.count(display['retainedArchive']['path'])==1; link[link.index(display['retainedArchive']['path'])]=display['archive']['path']
    # The heap symbols must be visible in .dynsym for libc's public application contract.
    link+=['--export-dynamic-symbol=sceLibcHeapSize','--export-dynamic-symbol=sceLibcHeapExtendedAlloc']
    for symbol in ('open','close','read','write','pread','pwrite'): link+=['--wrap='+symbol]
    pos=link.index(base['activeJvmArchive']['path']); link[pos:pos]=[lan['archive']['path']]+[objects[n]['path'] for n in ('fps','native_heap','io_profile','output_status')]
    link=[x for x in link if not x.startswith('--Map=')]; elf=out/'minecraft-c1.elf'; link[link.index('-o')+1]=str(elf); link+=['--Map='+str(out/'link.map')]; run(link,'strict-bundled-gameplay-link')
    symbols=run([LLVM/'llvm-readelf.exe','--dyn-syms',elf],'verify-libc-heap-dynamic-exports')
    for name in ('sceLibcHeapSize','sceLibcHeapExtendedAlloc'): assert re.search(r'GLOBAL\s+DEFAULT\s+\d+\s+'+name+r'\b',symbols),name
    payloads=dict(base['minecraftLaunchPayloads']); payloads['runtime/ps4-real-minecraft-launch.jar']=bridge
    checked(base['activeJvmArchive']); checked(base['audioOutArchive'])
    result=dict(base); result.update(status='bundled_LAN_display_FPS_native_heap_and_world_telemetry_console_pending',appVersion='1.75',buildId=build,baseline=bind(bp),outputDirectory=str(out),executable=bind(elf),objects=objects,sources=sources+[bind(__file__),bind(HERE/'runtime.h'),display['source']]+[u['source'] for u in lan['units']],commands=commands,linkMap=bind(out/'link.map'),observerJar=bridge,minecraftLaunchPayloads=payloads,javaSources=[bind(p) for p in java],metadataSource=bind(out/'game_status.cpp'),metadataObject=objects['game_status'],lanNativeBuild=bind(lanp),displayNativeBuild=bind(displayp),newLanBindings=lan['nativeBindings'],preservedStaticBindings=old_count,staticBindings=len(rows),nativeHeapArenaRequestMiB=256,nativeHeapActualLimitVerified=False,originalSignedJarModified=False,consoleTested=False,performanceImprovementMeasured=False,priorRuntimeAndBridgePreserved=False,all568JvmArchiveMembersUnchanged=True,audioArchiveByteIdentical=True,legacyProbesDefaultDisabled=True)
    report.write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(dict(report=str(report),buildId=build,elf=str(elf))))
if __name__=='__main__': main()
