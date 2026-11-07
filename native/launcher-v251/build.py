"""AliLauncher by AliHashemYT: USB frontend/services on proven Java17 runtime.

Recompile every frontend unit against the merged headers. Rebind all fifteen
game inputs to the actual bridge; never disable the native hash preflight.
"""
import hashlib, importlib.util, json, re, shutil, subprocess, uuid, zipfile
from pathlib import Path
from common import *

def main():
    branch = subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
    assert branch == 'experimental/java25'
    assert not subprocess.check_output(['git','diff','HEAD','--name-only'],cwd=ROOT,text=True).strip()
    regressionPath=ROOT/'artifacts/alilauncher-mega251-regressions-v1.json'
    regression=json.loads(regressionPath.read_text(encoding='utf8'))
    assert regression['status']=='all_available_PC_and_native_component_checks_passed_not_PS4'
    for receipt in regression['componentReceipts']:
        assert bind(receipt['path'])==receipt
        for row in json.loads(Path(receipt['path']).read_text(encoding='utf8'))['sources']:assert bind(row['path'])==row
    for row in regression['sources']:assert bind(row['path'])==row
    base = json.loads(BASE.read_text(encoding='utf8'))
    gameFront=json.loads((ROOT/'artifacts/alilauncher-dev248-build-v1.json').read_text(encoding='utf8'))
    bridgeBase=gameFront['observerJar'];assert bind(bridgeBase['path'])==bridgeBase
    package = json.loads(BASE_PACKAGE.read_text(encoding='utf8'))
    assert bind(package['package']['path']) == package['package'], 'Preserve verified rollback'
    assert bind(base['observerJar']['path']) == base['observerJar']
    out = output('alilauncher-dev251'); commands=[]
    commit = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    # Source-local quoted includes must resolve to the same current UI structs.
    tree = out/'frontend-source'
    shutil.copytree(ROOT/'native/launcher-v231',tree,ignore=shutil.ignore_patterns('__pycache__'))
    # Frozen sources are read-only; only the newly generated build copy changes.
    for copied in tree.rglob('*'):
        if copied.is_file():copied.chmod(0o666)
    archived = Path(package['outputDirectory'])/'package/sources/alilauncher-dev234'
    for part in ['core','auth']:
        for source in (archived/part).glob('*'):
            if source.is_file() and source.suffix in ['.cpp','.h','.c']:
                shutil.copyfile(source,tree/part/source.name)
    for part in ['core','input']:
        for source in (HERE/part).glob('*') if (HERE/part).exists() else []:
            if source.is_file(): shutil.copyfile(source,tree/part/source.name)
    # Retain the later, checked Java25 route and its fresh-process account
    # handoff while compiling the new UI with one consistent header layout.
    routeSources=[]
    for name,target in [('launcher_platform.cpp','core/platform.cpp'),('launcher_store.cpp','core/store.cpp'),('launcher_auth_handoff.cpp','auth/handoff.cpp')]:
        rows=[r for r in gameFront['sources'] if Path(r['path']).name==name]
        if not rows and name=='launcher_store.cpp':
            # Later incremental receipts omitted this retained source row.
            # Recover its checked origin, proving the object was retained too.
            origin=json.loads((ROOT/'artifacts/alilauncher-dev235-build-v1.json').read_text(encoding='utf8'))
            assert origin['objects']['launcher_store']==gameFront['objects']['launcher_store']
            rows=[r for r in origin['sources'] if Path(r['path']).name==name]
        assert len(rows)==1,name
        row=rows[0];assert bind(row['path'])==row
        text=Path(row['path']).read_text(encoding='utf8')
        if name=='launcher_platform.cpp':
            anchor='  if(!action)action=bridge.input(usb,ui,store,&selected,copying);'
            assert text.count(anchor)==1
            text=text.replace(anchor,anchor+'\n  if(!action&&ui.nativeExperimentRequest&&!copying&&!ui.serviceBusy){ui.nativeExperimentRequest=0;action=5;event("explicit_C2_test_requested",0);}')
            anchor=' if(action==4){orbiscraft_handoff_clear();return sceSystemServiceLoadExec("/app0/eboot.bin",nullptr);}'
            assert text.count(anchor)==1
            text=text.replace(anchor,' if(action==5){event("fresh_process_C2_test_loadexec",0);int result=sceSystemServiceLoadExec("/app0/c2bench.bin",nullptr);event("C2_loadexec_returned",result);return result?result:EIO;}\n'+anchor)
        (tree/target).write_text(text,encoding='utf8');routeSources.append(row)
    notice=ROOT/'native/minecraft-263/game240/startup_notice.h';shutil.copyfile(notice,tree/'core/startup_notice.h')
    # Verify every original compile source against its receipt even when the
    # original development directory has since been archived outside the repo.
    for row in base['sources']:
        original=Path(row['path'])
        if '/native/dev-v234/' in original.as_posix():
            original=archived/original.relative_to(ROOT/'native/dev-v234')
        actual=bind(original)
        assert all(actual[k]==row[k] for k in ['bytes','sha256']), str(original)
    classes=out/'service-classes'; classes.mkdir()
    sources=[p for p in sorted((HERE/'services').glob('*.java')) if not p.stem.endswith('Reference')]
    assert all(p.is_file() for p in sources)
    command=[JDK/'javac.exe','-encoding','UTF-8','-source','17','-target','17',
             '-XDstringConcat=inline','-proc:none','-sourcepath',str(HERE/'services'),
             '-cp',bridgeBase['path']+';'+str(xz_jar()),'-d',classes,*sources]
    commands.append(run(command,out,'compile-usb-services'))
    replacements={p.relative_to(classes).as_posix():p.read_bytes() for p in classes.rglob('*.class')}
    replacements['org/ps4java/services/native-runtimes.json']=RUNTIME_LOCK.read_bytes()
    # Base Java8 decoder classes only; no host module-info or desktop natives.
    with zipfile.ZipFile(xz_jar()) as decoder:
        for name in decoder.namelist():
            if name.startswith('org/tukaani/xz/') and name.endswith('.class'):replacements[name]=decoder.read(name)
    jar=out/'ps4-real-minecraft-launch.jar'; preserved=0
    owners={p.stem for p in sources}
    with zipfile.ZipFile(bridgeBase['path']) as old, zipfile.ZipFile(jar,'w') as new:
        for info in old.infolist():
            name=info.filename
            if name.startswith('org/ps4java/services/') and name.rsplit('/',1)[-1].split('$')[0].removesuffix('.class') in owners:
                continue
            new.writestr(info,old.read(name)); preserved+=1
        for name,data in sorted(replacements.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_STORED
            new.writestr(info,data)
    # No game/authentication/renderer class may change as a side effect.
    with zipfile.ZipFile(bridgeBase['path']) as old, zipfile.ZipFile(jar) as new:
        for name in old.namelist():
            if not name.startswith('org/ps4java/services/'):
                assert old.read(name)==new.read(name), name
    identity='alilauncher-dev251-'+uuid.uuid4().hex[:16]
    (out/'identity.h').write_text('#pragma once\n#define PS4JAVA_GPU_BUILD_ID "'+identity+'"\n',encoding='utf8')
    objects=dict(base['objects']); swapped={}; compiled=[]
    for row in base['commands']:
        command=list(row['command'])
        if '-c' not in command: continue
        original=Path(command[command.index('-c')+1])
        if original.name=='session.cpp':continue
        if not any(original.is_relative_to(ROOT/'native'/p) for p in ['launcher-v231','dev-v234']):continue
        prefix=ROOT/'native'/('dev-v234' if original.is_relative_to(ROOT/'native/dev-v234') else 'launcher-v231')
        source=tree/original.relative_to(prefix);dest=out/('frontend-'+source.stem+'.o')
        old=command[command.index('-o')+1]
        command=[v.replace(str(ROOT/'native/launcher-v231'),str(tree)).replace(str(ROOT/'native/dev-v234'),str(tree)) for v in command if v!='-H']
        command[1:1]=['-I',str(out),'-I',str(tree/'auth'),'-I',str(tree/'core')]
        command[command.index('-c')+1]=str(source);command[command.index('-o')+1]=str(dest)
        commands.append(run(command,out,'compile-'+source.stem));swapped[old]=str(dest);compiled.append(bind(source))
        for key,value in list(objects.items()):
            if value['path']==old:objects[key]=bind(dest)
    inputs=[]
    for row in base['preflightInputs']:
        source=Path(package['outputDirectory'])/'package'/row['path'].removeprefix('/app0/')
        if row['path'].endswith('/ps4-real-minecraft-launch.jar'):source=jar
        actual=bind(source)
        if source!=jar:assert all(actual[k]==row[k] for k in ['bytes','sha256'])
        inputs.append(dict(path=row['path'],bytes=actual['bytes'],sha256=actual['sha256']))
    assert len(inputs)==15
    olddir=Path(base['objects']['session']['path']).parent
    shutil.copyfile(olddir/'session.cpp',out/'session.cpp');shutil.copyfile(olddir/'launch_profile.h',out/'launch_profile.h')
    header=(olddir/'minecraft_inputs.h').read_text(encoding='utf8')
    byPath={row['path']:row for row in inputs};matched=[]
    def inputRow(match):
        path=match[1];assert path in byPath and path not in matched;matched.append(path)
        row=byPath[path]
        return '{"'+path+'",'+str(row['bytes'])+'ULL,"'+row['sha256']+'"}'
    header=re.sub(r'\{"([^"]+)",\s*\d+ULL,\s*"[0-9a-f]{64}"\}',inputRow,header)
    assert len(matched)==15
    (out/'minecraft_inputs.h').write_text(header,encoding='utf8')
    command=list(next(row['command'] for row in base['commands'] if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name=='session.cpp'))
    command[1:1]=['-I',str(out),'-I',str(tree/'auth'),'-I',str(tree/'core')]
    command[command.index('-c')+1]=str(out/'session.cpp');command[command.index('-o')+1]=str(out/'session.o')
    commands.append(run(command,out,'compile-current-15-input-preflight'))
    swapped[objects['session']['path']]=str(out/'session.o');objects['session']=bind(out/'session.o')
    link=list(next(row['command'] for row in base['commands'] if '-pie' in row['command']))
    providers=[]
    for value in link:
        if value.endswith(('.o','.a')):providers.append(bind(value))
    for old,new in swapped.items():assert link.count(old)==1;link[link.index(old)]=new
    # New native USB bridge uses real Orbis kernel calls. Compile with exactly
    # the same target/SDK/JNI flags as the service translation unit.
    command=list(next(row['command'] for row in commands if '-c' in row['command'] and Path(row['command'][row['command'].index('-c')+1]).name=='services.cpp'))
    native=HERE/'native/usb_probe.cpp';dest=out/'usb-probe.o'
    command[command.index('-c')+1]=str(native);command[command.index('-o')+1]=str(dest)
    commands.append(run(command,out,'compile-actual-native-usb-kernel-bridge'))
    compiled.append(bind(native));objects['usb_probe']=bind(dest)
    index=next(n for n,value in enumerate(link) if value.endswith('.a'));link.insert(index,str(dest))
    elf=out/'alilauncher-dev251.elf';link[link.index('-o')+1]=str(elf)
    link=[v for v in link if not v.startswith('--Map=')]+['--Map='+str(out/'link.map')]
    commands.append(run(link,out,'link-native-usb-milestone'))
    assert inputs[13]['sha256'].encode() in elf.read_bytes()
    report('alilauncher-dev251-build-v1.json',dict(schema=1,version='2.51',buildId=identity,
        sourceCommit=commit,sourceBranch=branch,outputDirectory=str(out),executable=bind(elf),
        observerJar=bind(jar),baseline=bind(BASE),baselinePackage=bind(BASE_PACKAGE),rollback=package['package'],
        objects=objects,commands=commands,preflightInputs=inputs,preflightHeader=bind(out/'minecraft_inputs.h'),
        sources=[*compiled,*[bind(p) for p in sources],*[bind(p) for p in sorted(HERE.rglob('*')) if p.is_file() and '__pycache__' not in p.parts]],
        retainedLinkProviders=providers,preservedBridgeEntries=preserved,changedBridgeClasses=sorted(replacements),
        gameSessionBodyUnchanged=True,java17VmUnchanged=True,gpuAudioNetworkingUnchanged=True,
        accountClassesByteIdenticalTo248=True,worldsMigrated=False,physicalPS4Tested=False,java25RouteSources=routeSources,java25RouteNotice=bind(notice),bridgeBase=bridgeBase,
        regression=bind(regressionPath),nativeUsbKernelBridgeAdded=True,decoder=bind(xz_jar()),runtimeCatalog=bind(RUNTIME_LOCK),
        measuredChunkSpeedup=None,privateOnly=True,publicRedistributionReady=False))

if __name__=='__main__':main()
