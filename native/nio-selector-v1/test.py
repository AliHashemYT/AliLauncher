"""Execute every selected production C JNI body with real host JNI/injected OS.

This does not substitute the Windows selector for the target BSD selector.
The event declaration and OS constants are extracted from the bound target SDK.
"""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util,json,os,re,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('selector_builder',HERE/'build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

def main():
    target=ROOT/'artifacts/nio-selector-reference-v1.json';assert not target.exists()
    buildpath=ROOT/'artifacts/nio-selector-build-v1.json';build=json.loads(buildpath.read_text());assert build['bindingCount']==20
    out=Path('D:/PS4-Java-Builds/nio-selector-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=b.binding(p)
        if row:assert value==row,str(p)
        if value['path'] in inputs:assert inputs[value['path']]==value
        inputs[value['path']]=value;return value
    bind(__file__);bind(buildpath);bind(HERE/'build.py')
    for row in build['inputs']:bind(row['path'],row)
    helper=ROOT/'native/openjdk/prepare-source.py';bind(helper)
    spec=importlib.util.spec_from_file_location('selector_test_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
    env=dict(os.environ);env['PATH']=str(b.JDK/'bin')+os.pathsep+str(b.LLVM)+os.pathsep+env.get('PATH','')
    for k in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(k,None)
    def run(c,n):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log);return p.stdout
    sdk=b.SDK/'include';event=(sdk/'orbis/_types/kernel.h').read_text();event=extract.extract_function(event,'struct kevent {')+';\n'
    assert 'uintptr_t' in event and 'intptr_t' in event
    constants={}
    for filename,names in [('orbis/_types/kernel.h',['EVFILT_READ','EVFILT_WRITE','EV_ADD','EV_DELETE','EV_CLEAR','EV_EOF']),
                            ('bits/fcntl.h',['O_NONBLOCK','F_GETFL','F_SETFL']),
                            ('poll.h',['POLLIN','POLLOUT','POLLERR','POLLHUP','POLLNVAL']),
                            ('bits/errno.h',['EINTR','EIO','EAGAIN','EBADF','EINVAL','EMFILE'])]:
        p=sdk/filename;bind(p);text=p.read_text()
        for name in names:
            found=re.search(r'^#\s*define\s+'+name+r'\s+(-?(?:0x[0-9a-fA-F]+|[0-9]+))\b',text,re.M);assert found,name
            value=found[1];constants[name]=int(value,8 if len(value)>1 and value.startswith('0') and not value.lower().startswith('0x') else 0)
    assert constants['EAGAIN']==35 and constants['O_NONBLOCK']==4
    eventheader=out/'reference_event.h';eventheader.write_text('#pragma once\n#include <stdint.h>\n'+event+'\n'.join('#define TARGET_'+n+' '+str(v) for n,v in constants.items())+'\n');bind(eventheader)
    common='''#include "reference_api.h"
#include "jni_util.h"
#include "jlong.h"
#include "nio.h"
#include <errno.h>
#undef EINTR
#undef EIO
#undef EAGAIN
#undef EWOULDBLOCK
#define EINTR TARGET_EINTR
#define EIO TARGET_EIO
#define EAGAIN TARGET_EAGAIN
#define EWOULDBLOCK TARGET_EAGAIN
#define RESTARTABLE(cmd,res) do { do { res=cmd; } while(res==-1 && errno==EINTR); } while(0)
'''
    headers=Path(build['generatedHeaders'][0]['path']).parent;units=[];body_hashes=[]
    for unit in build['units']:
        text=Path(unit['source']['path']).read_text();name=Path(unit['source']['path']).name
        code=text.split('*/',1)[0]+'*/\n'+common
        if name=='kqueue.c':
            code+='''#include "sun_nio_ch_KQueue.h"
#define timespec ReferenceTimespec
#define kqueue ref_kqueue
#define kevent(...) ref_kevent(__VA_ARGS__)
'''
            # Reuse the actual field helper from the production header.
            helpertext=(HERE/'orbis_event.h').read_text();code+=extract.extract_function(helpertext,'static inline void ps4java_event_set(')+'\n'
            code+='#define EV_SET(e,i,f,g,ff,d,u) ps4java_event_set(e,i,f,g,ff,d,u)\n'
            clazz='KQueue'
        elif name=='selector_pipe.c':
            code+='''#include "sun_nio_ch_IOUtil.h"
#define F_GETFL TARGET_F_GETFL
#define F_SETFL TARGET_F_SETFL
#define O_NONBLOCK TARGET_O_NONBLOCK
#define pipe ref_pipe
#define fcntl ref_fcntl
#define read ref_read
#define write ref_write
#define close ref_close
'''
            body=extract.extract_function(text,'static int\nconfigureBlocking(');code+=body+'\n';clazz='IOUtil'
        else:
            code+='#include "sun_nio_ch_Net.h"\nstatic jclass isa_class;\nstatic jmethodID isa_ctorID;\n'
            for n in ('POLLIN','POLLOUT','POLLERR','POLLHUP','POLLNVAL'):code+='#define '+n+' TARGET_'+n+'\n'
            clazz='Net'
        for row in build['jniMethods']:
            if row['clazz']!=clazz:continue
            body=extract.extract_function(text,row['symbol']+'(');code+='JNIEXPORT '+row['returnType']+' JNICALL\n'+body+'\n'
            body_hashes.append(dict(symbol=row['symbol'],productionBodySha256=__import__('hashlib').sha256(body.encode()).hexdigest()))
        path=out/name;path.write_text(code);bind(path);units.append(path)
    # Reuse the actual production conversion function, not a successful stub.
    stream=json.loads((ROOT/'artifacts/nio-stream-build-v1.json').read_text());bind(ROOT/'artifacts/nio-stream-build-v1.json')
    p=stream['units'][0]['source'];bind(p['path'],p);text=Path(p['path']).read_text()
    convert=out/'return_conversion.c';convert.write_text(text.split('*/',1)[0]+'*/\n'+common+extract.extract_function(text,'jint\nconvertReturnVal(')+'\n');bind(convert);units.append(convert)
    fixture=HERE/'reference_fixture.cpp';bind(fixture);bind(HERE/'reference_api.h')
    includes=[HERE,out,headers,b.JDK/'include',b.JDK/'include/win32',
              b.SOURCE/'src/java.base/share/native/libjava',b.SOURCE/'src/java.base/windows/native/libjava',
              b.SOURCE/'src/java.base/share/native/libnio/ch',b.SOURCE/'src/hotspot/share/include',b.SOURCE/'src/hotspot/os/windows/include']
    flags=['-O2','-g']
    for p in includes:flags+=['-I',p]
    objects=[]
    for src in [*units,fixture]:
        obj=out/(src.stem+'.o');cpp=src.suffix=='.cpp'
        run([b.LLVM/('clang++.exe' if cpp else 'clang.exe'),'-std='+('c++17' if cpp else 'c11'),*flags,'-c',src,'-o',obj],'compile-'+src.stem);bind(obj);objects.append(obj)
    exe=out/'reference.exe';run([b.LLVM/'clang++.exe',*objects,'-o',exe],'link');bind(exe);bind(b.JDK/'bin/server/jvm.dll')
    execution=run([exe,b.JDK/'bin/server/jvm.dll'],'execute');match=re.search(r'SELECTOR_REFERENCE_PASS checks=(\d+) create=0 destroy=0',execution);assert match
    assert len(body_hashes)==20
    for row in list(inputs.values()):assert b.binding(row['path'])==row
    result=dict(schema=1,status='passed_actual_selector_pipe_net_init_bodies_with_desktop_jni',build=bind(buildpath),outputDirectory=str(out),checks=int(match[1]),
        actualDesktopJniExecuted=True,osBoundaryInjected=True,windowsSelectorSubstituted=False,consoleTested=False,
        targetConstants=constants,productionFunctionBodies=body_hashes,commands=commands,inputs=list(inputs.values()),execution=execution.strip(),
        scope='Every selected production JNI body and actual shared return conversion executed with real host JNI and SDK-numbered fault injections. Tests layout, timeout conversion, event buffer canaries, errno, interrupted calls, pipe configuration/ownership and actual Net class metadata. OS operations and existing InetAddress cache helper are injected; no target queue, Java selector, TCP or TLS execution.')
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=result['status'],checks=result['checks'],report=str(target))))
if __name__=='__main__':main()
