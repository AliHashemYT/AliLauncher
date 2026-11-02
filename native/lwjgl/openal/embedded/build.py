"""Append three actual OpenAL JNI bindings and strict-link the full verified JVM.

Only a private registry member/table changes. Immutable archives remain intact.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,shutil,subprocess,tarfile
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).parent
EXPECTED={'JNI_OnLoad_lwjgl_openal','Java_org_lwjgl_openal_OrbisOpenALLibrary_lookup','Java_org_lwjgl_openal_OrbisOpenALLibrary_moduleHandle'}
def binding(p,expected=None):
    p=Path(p).resolve()
    with p.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    if expected is not None and digest!=expected:raise ValueError('Changed preserved input: '+str(p))
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':digest}
def main():
    out=Path('D:/PS4-Java-Builds/openal-embedded-runtime')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,expected=None):
        row=binding(p,expected);key=row['path']
        if key in inputs and inputs[key]!=row:raise ValueError('Conflicting input '+key)
        inputs[key]=row;return row
    def read(p):bind(p);return json.loads(Path(p).read_text(encoding='utf-8-sig'))
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';sdk=ROOT/'.deps/openorbis-0.5.4';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    def run(command,name):
        command=list(map(str,command));bind(command[0]);p=subprocess.run(command,env=env,capture_output=True,text=True,errors='replace',timeout=300);log=out/(name+'.log');log.write_text(p.stdout+p.stderr);commands.append({'command':command,'exitCode':p.returncode,'log':binding(log)})
        if p.returncode:raise ValueError(name+' failed: '+str(log))
        return p.stdout
    report={'schema':1,'status':'openal_embedded_build_pending','outputDirectory':str(out),'inputs':None,'commands':commands,'consoleTested':False,'embeddedJavaOpenALExecuted':False,'audibleToneConfirmed':False,'nativePlay':False,'scope':'Private verified JVM registry/table extension and actual full-JVM/AudioOut static link. This builds no console package and executes no target JVM or audio.'}
    try:
        bind(__file__);priorPath=ROOT/'artifacts/openjdk-zero-stb-candidate.json';prior=read(priorPath);provider=read(ROOT/'artifacts/openal-lwjgl-native-build.json');java=read(ROOT/'artifacts/openal-lwjgl-java-build.json');backend=read(ROOT/'artifacts/openal-audioout-orbis-build.json');baseline=read(ROOT/'artifacts/diagnostic-1.41-candidate.json')
        assert prior['status']=='compiled_and_strict_linked_stb_runtime' and prior['staticBindings']==4276 and prior['preservedVmMembers']==503 and prior['registryCapacity']==8192
        assert provider['status']=='compiled_and_strict_linked_orbis_openal_jni_provider' and set(provider['newBindings'])==EXPECTED and len(provider['newBindings'])==3
        assert backend['status']=='compiled_native_openal_audioout_backend'
        for dependency in (prior,provider,java,backend):
            for row in dependency['inputs']:bind(row['path'],row['sha256'])
        for key in ('registrySource','registryObject','tableSource','tableObject','hotspotArchive'):bind(prior[key]['path'],prior[key]['sha256'])
        for row in (provider['object'],backend['archive'],java['jar'],java['coreJar']):bind(row['path'],row['sha256'])
        record=Path(baseline['directory'])/'build-commands.jsonl';bind(record)
        old=next(row for row in reversed([json.loads(line) for line in record.read_text(encoding='utf-8-sig').splitlines()]) if row['program'].endswith('ld.lld.exe'))
        source=Path(prior['registrySource']['path']).read_text();anchor=' && strcmp(name, "JNI_OnLoad_lwjgl_stb")'
        assert source.count(anchor)==1 and source.count('count > 8192')==1 and 'JNI_OnLoad_lwjgl_openal' not in source
        registry=out/'zero-builtin-registry.cpp';registry.write_text(source.replace(anchor,anchor+' && strcmp(name, "JNI_OnLoad_lwjgl_openal")'))
        registryObject=out/'zero-builtin-registry.o';command=list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem=='compile-registry'));command[command.index('-c')+1]=str(registry);command[command.index('-o')+1]=str(registryObject);run(command,'compile-registry')
        prefix,rest=Path(prior['tableSource']['path']).read_text().split('static const Ps4jvmBuiltinSymbol table[] = {\n',1);rows,suffix=rest.split('};\n',1)
        names=dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},',rows));original=dict(names);assert len(names)==4276 and not EXPECTED&set(names)
        for index,name in enumerate(sorted(EXPECTED)):
            if name=='JNI_OnLoad_lwjgl_openal':alias=name;prefix+='extern "C" JNIEXPORT jint JNICALL '+name+'(JavaVM*,void*);\n'
            else:alias='openal_builtin_symbol_'+str(index);prefix+='extern "C" void '+alias+'(void) __asm__("'+name+'");\n'
            names[name]='reinterpret_cast<Ps4jvmBuiltinFunction>(&'+alias+')'
        assert len(names)==4279 and all(names[name]==value for name,value in original.items())
        table=out/'zero-builtin-table.cpp';table.write_text(prefix+'static const Ps4jvmBuiltinSymbol table[] = {\n'+''.join('  {"'+name+'", '+names[name]+'},\n' for name in sorted(names))+'};\n'+suffix)
        tableObject=out/'zero-builtin-table.o';command=list(next(row['command'] for row in prior['commands'] if Path(row['log']).stem=='compile-table'));command[command.index('-c')+1]=str(table);command[command.index('-o')+1]=str(tableObject);run(command,'compile-table')
        toolsPath=ROOT/'native/libnio/build-runtime-candidate.py';bind(toolsPath);spec=importlib.util.spec_from_file_location('openal_ar_tools',toolsPath);tools=importlib.util.module_from_spec(spec);spec.loader.exec_module(tools)
        archive=out/'libhotspot-zero-openal.a';shutil.copyfile(prior['hotspotArchive']['path'],archive);before=tools.ar_members(archive);run([llvm/'llvm-ar.exe','r',archive,registryObject],'replace-only-private-registry');after=tools.ar_members(archive)
        assert len(before)==504 and set(before)==set(after) and all(before[k]==after[k] for k in before if k!='zero-builtin-registry.o') and before['zero-builtin-registry.o']!=after['zero-builtin-registry.o']
        fetch=read(ROOT/'artifacts/gpu-source-fetch.json');compatSource=next(x for x in fetch['sources'] if x['name']=='orbis-compat');compat=Path(compatSource['directory']);compatArchive=compat/'build/liborbis-compat.a';bind(compatArchive)
        bind(compatSource['archive']['path'],compatSource['archive']['sha256'])
        sysconfSource=compat/'src/orbis_sysconf.cpp';bind(sysconfSource)
        # The broad compatibility archive also interposes abort_message, which
        # collides with the verified SDK libc++abi. OpenAL only needs the unique
        # sysconf adapter, so compile that pinned source directly. This keeps all
        # existing CRT, TLS, abort and PCM providers unchanged.
        dtorSource=compat/'src/orbis_thread_atexit.c';bind(dtorSource)
        with tarfile.open(compatSource['archive']['path'],'r:gz') as tar:
            member=next(x for x in tar.getmembers() if x.name.endswith('/src/orbis_sysconf.cpp'))
            assert tar.extractfile(member).read()==sysconfSource.read_bytes()
            member=next(x for x in tar.getmembers() if x.name.endswith('/src/orbis_thread_atexit.c'))
            assert tar.extractfile(member).read()==dtorSource.read_bytes()
        sysconfObject=out/'openal-orbis-sysconf.o';dep=out/'openal-orbis-sysconf.d'
        run([llvm/'clang++.exe','--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-fno-stack-protector','-fno-exceptions','-fno-rtti','-ffunction-sections','-fdata-sections','-D__ORBIS__=1','-D__PS4__=1','-isysroot',sdk,'-isystem',sdk/'include/c++/v1','-isystem',compat/'include','-isystem',sdk/'include','-include','orbis_prefix.h','-MD','-MF',dep,'-c',sysconfSource,'-o',sysconfObject],'compile-only-required-compat-sysconf')
        bind(sysconfObject)
        for token in re.split(r'(?<!\\)\s+',dep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            p=Path(token.replace('\\ ',' '))
            if p.is_file():bind(p)
        # Real per-thread destructor registration is required by OpenAL's RAII
        # context holder. Preserve the public implementation's callback/LIFO
        # behavior, with one necessary error check for failed key acquisition.
        dtorPrivate=out/'openal-thread-atexit.c';dtorText=dtorSource.read_text();keyAnchor='static pthread_once_t orbis_thread_dtor_once = PTHREAD_ONCE_INIT;';createAnchor='   pthread_key_create(&orbis_thread_dtor_key, orbis_thread_dtor_run);';onceAnchor='   if (pthread_once(&orbis_thread_dtor_once, orbis_thread_dtor_init) != 0)'
        assert dtorText.count(keyAnchor)==dtorText.count(createAnchor)==dtorText.count(onceAnchor)==1
        dtorPrivate.write_text(dtorText.replace(keyAnchor,keyAnchor+'\nstatic int orbis_thread_dtor_key_code = -1;').replace(createAnchor,'   orbis_thread_dtor_key_code = pthread_key_create(&orbis_thread_dtor_key, orbis_thread_dtor_run);').replace(onceAnchor,onceAnchor+'\n       || orbis_thread_dtor_key_code != 0'))
        # Join the added condition inside the original parentheses.
        fixed=dtorPrivate.read_text().replace('orbis_thread_dtor_init) != 0)\n       || orbis_thread_dtor_key_code != 0','orbis_thread_dtor_init) != 0\n       || orbis_thread_dtor_key_code != 0)');dtorPrivate.write_text(fixed)
        dtorObject=out/'openal-thread-atexit.o';dtorDep=out/'openal-thread-atexit.d';run([llvm/'clang.exe','--target=x86_64-pc-freebsd12-elf','-std=gnu11','-O2','-g','-fPIC','-fno-stack-protector','-ffunction-sections','-fdata-sections','-D__ORBIS__=1','-isysroot',sdk,'-isystem',compat/'include','-isystem',sdk/'include','-MD','-MF',dtorDep,'-c',dtorPrivate,'-o',dtorObject],'compile-required-real-thread-destructors');bind(dtorPrivate);bind(dtorObject)
        for token in re.split(r'(?<!\\)\s+',dtorDep.read_text().replace('\\\n',' ').split(': ',1)[1].strip()):
            p=Path(token.replace('\\ ',' '))
            if p.is_file():bind(p)
        linked=out/'jvm-real-audioout-link.elf';extract=out/'archive-extraction.tsv';mapFile=out/'link.map';command=[old['program'],*old['arguments']]
        for oldPath,newPath in ((prior['hotspotArchive']['path'],archive),(prior['tableObject']['path'],tableObject)):
            assert command.count(oldPath)==1;command[command.index(oldPath)]=str(newPath)
        command[command.index('-o')+1]=str(linked);command[command.index('--start-group'):command.index('--start-group')]=[provider['object']['path'],str(sysconfObject),str(dtorObject)];command.insert(command.index('--end-group'),backend['archive']['path'])
        command.extend(['--why-extract='+str(extract),'--Map='+str(mapFile),'--trace-symbol=orbis_sysconf','--trace-symbol=__tls_get_addr','--trace-symbol=ps4java_pcm_write'])
        for arg in command:
            if Path(arg).is_file():bind(arg)
        report.update(registrySource=binding(registry),registryObject=binding(registryObject),tableSource=binding(table),tableObject=binding(tableObject),hotspotArchive=binding(archive),staticBindings=4279,baselineBindingsPreserved=4276,addedBindings=sorted(EXPECTED),registryCapacity=8192,preservedVmMembers=503,preservedVmMemberHashes={k:v for k,v in before.items() if k!='zero-builtin-registry.o'},runtimeImage=prior['runtimeImage'],openALJar=java['jar'],coreJar=java['coreJar'],providerObject=provider['object'],audioOutArchive=backend['archive'],compatResolution={'source':binding(sysconfSource),'object':binding(sysconfObject),'sourceMatchesPinnedPublicArchive':True,'broadCompatArchiveLinked':False,'abortProviderPreserved':'existing SDK libc++abi; no abort interposer','pcmProviderPreserved':'existing immutable Diagnostics1.41 object','tlsProviderPreserved':'existing SDK libc'},baseline141LinkRecord=binding(record))
        report['compatResolution']['threadDestructor']={'publicSource':binding(dtorSource),'privateSource':binding(dtorPrivate),'object':binding(dtorObject),'publicSourceMatchesPinnedArchive':True,'onlySourceChange':'Reject failed pthread_key_create before accessing an unowned key','actualLifoCallbacksImplemented':True,'mainThreadExitHookUnavailable':True,'staticDsoLifetimeRequired':True}
        run(command,'strict-combined-jvm-audioout-link')
        definedText=run([llvm/'llvm-nm.exe','--extern-only','--defined-only',linked],'all-linked-binding-symbols');defined={line.split()[-1] for line in definedText.splitlines() if len(line.split())>=3};assert set(names)<=defined
        dynamic=run([llvm/'llvm-readelf.exe','--dynamic',linked],'dynamic');libs=re.findall(r'Shared library: \[([^]]+)\]',dynamic);undefined=run([llvm/'llvm-nm.exe','-D','-u',linked],'undefined');imports={line.split()[-1] for line in undefined.splitlines() if line.split()};providers=set()
        for lib in libs:
            path=sdk/'lib'/lib;bind(path);text=run([llvm/'llvm-nm.exe','-D','--defined-only',path],'provider-'+lib);providers.update(line.split()[-1] for line in text.splitlines() if len(line.split())>=3)
        assert imports<=providers and 'libSceAudioOut.so' in libs
        program=run([llvm/'llvm-readelf.exe','--program-headers',linked],'program-headers');assert len(re.findall(r'^\s*TLS\s',program,re.M))==1
        report.update(status='compiled_and_strict_linked_full_jvm_real_audioout',strictLink=binding(linked),archiveExtraction=binding(extract),linkMap=binding(mapFile),neededLibraries=libs,dynamicImportCount=len(imports),missingStrongProviders=[],all4279BindingsLinked=True,singleTlsSegment=True,duplicateSuppressionUsed=False,wholeCompatArchiveForced=False)
        for row in inputs.values():binding(row['path'],row['sha256'])
    except Exception as error:report.update(status='openal_embedded_build_blocked',error=str(error))
    report['inputs']=list(inputs.values());target=ROOT/'artifacts/openal-embedded-runtime-build.json';target.write_text(json.dumps(report,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps({'status':report['status'],'report':str(target),**({'error':report['error']} if 'error' in report else {})}))
    return int(report['status']=='openal_embedded_build_blocked')
if __name__=='__main__':raise SystemExit(main())
