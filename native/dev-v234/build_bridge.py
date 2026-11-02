#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.

Build the PERSONAL PRIVATE launch/services/auth/legacy/Fabric bridge from tracked Java
source plus pinned public compile APIs. No retained bridge, prior build receipt,
Minecraft client, world, account store, or external developer archive is read.
This is one component, NOT a complete native runtime/PKG build.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, re, subprocess, zipfile
ROOT=Path(__file__).resolve().parents[2]

def binding(path):
    with path.open('rb')as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return {'bytes':path.stat().st_size,'sha256':sha}

def source(path):
    if not isinstance(path,str) or not path or '\\' in path or ':' in path or path.startswith('/') or any(p in ['.','..',''] for p in path.split('/')):raise ValueError('Portable relative source path required')
    candidate=ROOT/path;p=candidate.resolve()
    if not p.is_relative_to(ROOT/'native') or p.suffix!='.java' or candidate.is_symlink():raise ValueError('Unsafe source manifest path')
    return p

def build(jdk,cache,out,variant='alpha',fetch=False,compare=None):
    lock_path=ROOT/'native/alpha/bridge/source-lock.json';lock=json.loads(lock_path.read_text(encoding='utf8'))
    dependencies=json.loads((ROOT/'release/dependencies.lock.json').read_text(encoding='utf8'))
    sources={}
    for row in lock['sources']:
        p=source(row['source'])
        if binding(p)!={k:row[k] for k in ['bytes','sha256']}:raise ValueError('Preserved source changed: '+row['name'])
        if row['name'] in sources:raise ValueError('Duplicate source name')
        sources[row['name']]=p
    late=[]
    for row in lock['lateSources']:
        p=source(row['source'])
        if binding(p)!={k:row[k] for k in ['bytes','sha256']}:raise ValueError('Preserved late source changed: '+row['name'])
        late.append(p)
    overrides=[source(path) for path in lock['alphaOverrides'].values()] if variant=='alpha' else []
    if variant=='alpha':
        overrides=[source('native/dev-v234/auth/AccountSession.java') if p.name=='AccountSession.java' else p for p in overrides]
        overrides += [source('native/dev-v234/auth/NativeAccountUi.java'),source('native/dev-v234/auth/ClientSession.java')]
    apis=[]
    for row in lock['compileApiSources']:
        p=source(row['source'])
        if binding(p)!={k:row[k] for k in ['bytes','sha256']}:raise ValueError('Compile API source changed: '+row['source'])
        apis.append(p)
    spec=importlib.util.spec_from_file_location('alpha_fetch',ROOT/'scripts/alpha-fetch.py');fetcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(fetcher)
    jars=[];deps={}
    for name in lock['compileDependencies']:
        row=next(r for r in dependencies['downloads'] if r['id']==name)
        p=fetcher.fetch(row,cache,offline=not fetch);jars.append(p);deps[name]=binding(p)
    out.mkdir(parents=True,exist_ok=False);env=dict(os.environ)
    for key in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(key,None)
    suffix='.exe' if os.name=='nt' else ''
    javac=jdk/'bin'/('javac'+suffix)
    version=subprocess.run([str(javac),'-version'],env=env,check=True,capture_output=True,text=True).stdout.strip()
    if version!='javac 17.0.16':raise ValueError('Pinned host javac 17.0.16 required, found '+version)
    classes=out/'classes';api_classes=out/'compile-only-classes';empty=out/'empty-sourcepath';empty.mkdir()
    flags=[str(javac),'-source','17','-target','17','--add-exports','java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED',
        '--add-exports','java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED','-proc:none','-encoding','UTF-8',
        '-XDstringConcat=inline','-sourcepath',str(empty)]
    compile_api=subprocess.run([*flags,'-cp',os.pathsep.join(map(str,jars)),'-d',str(api_classes),*map(str,apis)],env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180)
    (out/'compile-api.log').write_text(compile_api.stdout+compile_api.stderr,encoding='utf8',newline='\n')
    if compile_api.returncode:raise RuntimeError('Legacy compile API source build failed; see '+str(out/'compile-api.log'))
    args=[*flags,'-cp',os.pathsep.join(map(str,[*jars,api_classes])),'-d',str(classes),*map(str,sources.values())]
    compiled=subprocess.run(args,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180)
    (out/'compile.log').write_text(compiled.stdout+compiled.stderr,encoding='utf8',newline='\n')
    if compiled.returncode:raise RuntimeError('Complete source compilation failed; see '+str(out/'compile.log'))
    # The effective 2.31 bridge is a source hotfix layered over the initial
    # 2.27 build. Reproduce that order: javac inlines constants into dependants.
    # Recompiling all sources against the new AGENT constant changes diagnostics.
    for label,patches in [('late-source-pass',late),('alpha-source-pass',overrides)]:
        if not patches:continue
        for p in patches:
            text=p.read_text(encoding='utf8');package=re.search(r'^\s*package\s+([\w.]+)\s*;',text,re.M)
            if not package:raise ValueError('Source package required')
            parent=classes/package[1].replace('.','/')
            for file in parent.glob(p.stem+'*.class'):
                if file.name!=p.stem+'.class' and not file.name.startswith(p.stem+'$'):continue
                if not file.resolve().is_relative_to(classes.resolve()) or file.is_symlink():raise ValueError('Generated class escaped output')
                file.unlink()
        patched=subprocess.run([*flags,'-cp',os.pathsep.join(map(str,[*jars,api_classes,classes])),'-d',str(classes),*map(str,patches)],env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180)
        (out/(label+'.log')).write_text(patched.stdout+patched.stderr,encoding='utf8',newline='\n')
        if patched.returncode:raise RuntimeError(label+' compilation failed; see '+str(out/(label+'.log')))
    jar=out/'ps4-real-minecraft-launch.jar';rows={}
    # Stored entries and fixed metadata avoid platform/zlib/timestamp differences.
    with zipfile.ZipFile(jar,'x',compression=zipfile.ZIP_STORED)as archive:
        manifest=zipfile.ZipInfo('META-INF/MANIFEST.MF',(2020,1,1,0,0,0));manifest.external_attr=0o100644<<16
        archive.writestr(manifest,b'Manifest-Version: 1.0\r\nCreated-By: AliLauncher by AliHashemYT\r\n\r\n')
        for file in sorted(classes.rglob('*.class')):
            name=file.relative_to(classes).as_posix();raw=file.read_bytes()
            if raw[:4]!=b'\xca\xfe\xba\xbe' or int.from_bytes(raw[6:8],'big')!=61:raise ValueError('Unexpected class format/version')
            if name.startswith(('net/minecraft/','com/mojang/','net/fabricmc/','org/lwjgl/','org/objectweb/')):raise ValueError('Compile dependency or game class accidentally bundled')
            entry=zipfile.ZipInfo(name,(2020,1,1,0,0,0));entry.external_attr=0o100644<<16
            archive.writestr(entry,raw);rows[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    result={'schema':1,'creator':'AliHashemYT','status':'complete_bridge_source_build_passed','variant':variant,'javac':version,
        'sourceLock':binding(lock_path),'sources':{p.relative_to(ROOT).as_posix():binding(p) for p in [*sources.values(),*late,*overrides]},
        'compileOnlyApiSources':{p.relative_to(ROOT).as_posix():binding(p) for p in apis},
        'compileDependencies':deps,'jar':binding(jar),'classes':rows,'retainedCompiledBridgeUsedAsInput':False,
        'proprietaryMinecraftFilesUsed':False,'physicalPs4Tested':False,'fullNativeRuntimeBuildPassed':False,'pkgBuilt':False}
    if compare:
        with zipfile.ZipFile(compare)as old:
            previous={n for n in old.namelist() if n.endswith('.class')}
            changed=[n for n in sorted(previous&rows.keys()) if hashlib.sha256(old.read(n)).hexdigest()!=rows[n]['sha256']]
        result['comparisonOnly']={'reference':binding(compare),'missingClasses':sorted(previous-rows.keys()),'addedClasses':sorted(rows.keys()-previous),
                                 'changedClasses':changed,'identicalClassCount':len(previous&rows.keys())-len(changed)}
    result.update(privatePersonalAuthentication=variant=='alpha',privateAccountMemoryOnly=False,clientScopedEncryptedStorage=variant=='alpha',distributionPermitted=False,registrationOwnerPermissionVerified=False)
    (out/'bridge-build.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps({'status':result['status'],'variant':variant,'sourceCount':len(result['sources']),'classCount':len(rows),'jar':result['jar'],
                      'comparison':result.get('comparisonOnly'),'physicalPs4Tested':False}))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--jdk',type=Path,default=ROOT/'.deps/jdk-17.0.16+8')
    p.add_argument('--cache',type=Path,default=ROOT/'.deps/alpha-downloads');p.add_argument('--output',type=Path,required=True)
    p.add_argument('--variant',choices=['baseline','alpha'],default='alpha');p.add_argument('--fetch',action='store_true')
    p.add_argument('--compare-retained',type=Path,help='Optional AFTER-build bytecode comparison; never used as compile input')
    a=p.parse_args();build(a.jdk.resolve(),a.cache.resolve(),a.output.resolve(),a.variant,a.fetch,a.compare_retained)
if __name__=='__main__':main()
