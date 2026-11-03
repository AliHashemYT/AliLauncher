"""AliLauncher by AliHashemYT. Checked native providers for actual26.3 startup."""
import json,re,shutil,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def prepare(out,game):
    read=lambda n:json.loads((ROOT/'artifacts'/n).read_text(encoding='utf8'))
    components=read('minecraft263-components-v238.json');prior=read('minecraft263-verifier-v237.json')
    for r in [components['archive'],*components['supportObjects'],*components['sources'],prior['archive'],*prior['sources']]:assert bind(r['path'])==r
    commands=[];sources=[]
    def checked(c,label):
        r=run(c,out,label,300);commands.append(r);assert not r['exitCode'],r['log']['path'];return r
    old=next(r for r in game['objects'] if Path(r['path']).name=='orbis_zero_builtin_java.o')
    flags=list(next(r['command'] for r in game['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==old['path']));flags=flags[:flags.index('-c')]
    flags[1:1]=['-I',str(HERE/'game237')]
    origin=Path(next(r['path'] for r in prior['sources'] if Path(r['path']).name=='orbis_zero_builtin_java.cpp'))
    text=origin.read_text(encoding='utf8');anchor='#include "verifier_bridge.h"';assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\nextern "C" void* ali238_find_opengl_jni(const char*);')
    anchor='    if (!strcmp(name, "JNU_NewStringPlatform")) {';assert text.count(anchor)==1
    text=text.replace(anchor,'    if(!strncmp(name,"Java_org_lwjgl_opengl_",22)||!strcmp(name,"JNI_OnLoad_lwjgl_opengl")){void*p=ali238_find_opengl_jni(name);if(p){*address=p;return 0;}}\n'+anchor)
    registry=out/'orbis_zero_builtin_java.cpp';registry.write_text(text,encoding='utf8');obj=out/'orbis_zero_builtin_java.o';checked([*flags,'-c',registry,'-o',obj],'compile-bounded-OpenGL-auxiliary-registry');registryObject=bind(obj);sources.append(bind(registry))
    archive=out/'libjava25-game238-bootstrap.a';shutil.copyfile(prior['archive']['path'],archive)
    checked([LLVM/'llvm-ar.exe','r',archive,obj,*[r['path'] for r in components['supportObjects']]],'add-checked-filesystem-and-GL-provider')
    oldTable=Path(next(r['path'] for r in game['sources'] if Path(r['path']).name=='builtin-table.cpp'))
    symbols=set(re.findall(r'__asm__\("([^"]+)"\)',oldTable.read_text(encoding='utf8')));assert not symbols.intersection(components['mutationSymbols']);symbols=sorted(symbols|set(components['mutationSymbols']));assert len(symbols)<4096
    table=out/'builtin-table.cpp';table.write_text('#include "orbis_builtin_java.h"\n'+''.join('extern "C" void f'+str(i)+'() __asm__("'+n+'");\n' for i,n in enumerate(symbols))+'static const Ps4jvmBuiltinSymbol symbols[]={\n'+''.join('{"'+n+'",&f'+str(i)+'},\n' for i,n in enumerate(symbols))+'};\nextern "C" int ps4jvm_register_compiled_java(){return ps4jvm_register_builtin_java(symbols,sizeof(symbols)/sizeof(symbols[0]));}\n',encoding='utf8');sources.append(bind(table))
    providers=read('minecraft263-providers-v1.json');oldScope=next(r for r in providers['objects'] if Path(r['path']).name=='static-modules-game.o');assert bind(oldScope['path'])==oldScope
    scope=Path(oldScope['path']).with_suffix('.c');text=scope.read_text(encoding='utf8')
    def once(a,b):
        nonlocal text
        assert text.count(a)==1,a;text=text.replace(a,b,1)
    once('spvc={"spirv-cross",6};','spvc={"spirv-cross",6},opengl={"opengl",7};\nextern uintptr_t ali238_gl_symbol(const char*);')
    once('!strcmp(s,"spirv-cross")?&spvc:NULL;','!strcmp(s,"spirv-cross")?&spvc:!strcmp(s,"opengl")?&opengl:NULL;')
    once('&&scope!=&spvc)','&&scope!=&spvc&&scope!=&opengl)')
    once('    else if(scope==&spvc)address=ali263_find_spvc_symbol(s);','    else if(scope==&spvc)address=ali263_find_spvc_symbol(s);\n    else if(scope==&opengl)address=ali238_gl_symbol(s);')
    newScope=out/'static-modules-game.c';newScope.write_text(text,encoding='utf8');scopeObj=out/'static-modules-game.o'
    c=list(next(r['command'] for r in providers['commands'] if '-c' in r['command'] and r['command'][r['command'].index('-o')+1]==oldScope['path']));c[c.index('-c')+1]=str(newScope);c[c.index('-o')+1]=str(scopeObj);checked(c,'compile-actual-OpenGL-static-scope');sources.append(bind(newScope))
    front=read('alilauncher-dev235-build-v1.json');baseline=json.loads(Path(front['baseline']['path']).read_text(encoding='utf8'));bound={r['path']:r for r in baseline['retainedLinkProviders']}
    link=next(r['command'] for r in front['commands'] if '-pie' in r['command']);mesa=[]
    for name in ['libEGL.a','libgallium-26.3.0-devel.a','libglapi.a','libexpat.a']:
        p=next(s for s in link if Path(s).name==name);assert p in bound and bind(p)==bound[p];mesa.append(bound[p])
    jars={r['module']:r['jar'] for r in components['jars']}
    packaged=[]
    for r in game['packaged']:
        replacement=jars['lwjgl'] if Path(r['target']).name=='lwjgl-orbis-game-3.4.3.jar' else r['file'];packaged.append(dict(r,file=replacement))
    packaged.append(dict(target='game263/'+Path(jars['lwjgl-opengl']['path']).name,file=jars['lwjgl-opengl']))
    preflight=[dict(r,file=jars['lwjgl']) if r['target']=='/app0/game263/lwjgl-orbis-game-3.4.3.jar' else r for r in game['preflight']]
    preflight.append(dict(target='/app0/'+packaged[-1]['target'],file=jars['lwjgl-opengl']))
    originalGL=next(p for p in game['classpath'] if '/org/lwjgl/lwjgl-opengl/' in p);classpath=['/app0/'+packaged[-1]['target'] if p==originalGL else p for p in game['classpath']]
    result=dict(schema=1,status='genuine_bootstrap_provider_prepared_not_PS4_verified',archive=bind(archive),baselineArchive=dict(path=next(s for s in game['linkCommand'] if Path(s).name=='libjava25-game-bootstrap.a')),inheritedVerifierArchive=prior['archive'],objects=[registryObject,*components['supportObjects']],sources=[*sources,*components['sources'],bind(HERE/'game238/native238.py'),bind(HERE/'game238/components.py')],commands=commands,builtinTableSource=bind(table),scopeReplacement=dict(old=oldScope,new=bind(scopeObj)),mesaArchives=mesa,glArchive=components['archive'],extraLinkFlags=[s for s in link if s.startswith('--undefined=wsi_')],packaged=packaged,preflight=preflight,classpath=classpath,originalGLClasspath=originalGL,componentsReceipt=bind(ROOT/'artifacts/minecraft263-components-v238.json'),verifierReceipt=bind(ROOT/'artifacts/minecraft263-verifier-v237.json'),physicalPS4Tested=False)
    report('minecraft263-bootstrap-v238.json',result);return result
