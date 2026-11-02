"""Source-build the first real-client Java25 module closure for Orbis.

AliLauncher — created and maintained by AliHashemYT. Uses the pinned BSD tree;
the host JDK is a compiler/linker, never a source of target runtime classes.
"""
import argparse,json,os,sys,shutil,re,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from prepare_jlink_host import prepare

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--reuse-components',type=Path);args=parser.parse_args()
    verify_sources();out=output('java25-game-modules');commands=[];sources=[]
    previous=json.loads(args.reuse_components.read_text(encoding='utf8')) if args.reuse_components else None
    def checked(name,args):
        # javac/jmod response files preserve paths with spaces without a shell.
        args=list(map(str,args));rsp=out/(name+'.args')
        rsp.write_text('\n'.join('"'+s.replace('\\','/').replace('"','\\"')+'"' for s in args[1:])+'\n',encoding='utf8')
        r=run([args[0],'@'+str(rsp)],out,name,300);commands.append(r)
        if r['exitCode']:raise RuntimeError(r['log']['path'])
        return Path(r['log']['path']).read_text(encoding='utf8')
    base=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'))
    assert base['hostClassesCopied'] is False and bind(base['javaBaseJmod']['path'])==base['javaBaseJmod']
    jmods=out/'jmods';jmods.mkdir();shutil.copyfile(base['javaBaseJmod']['path'],jmods/'java.base.jmod')
    legal=out/'legal';legal.mkdir()
    for name in ['LICENSE','ADDITIONAL_LICENSE_INFO','ASSEMBLY_EXCEPTION']:shutil.copyfile(SOURCE/name,legal/name)
    tools=out/'tools'
    generator=SOURCE/'make/jdk/src/classes/build/tools/compileproperties/CompileProperties.java'
    checked('compile-properties-tool',[JDK/'javac.exe','-d',tools,generator])
    moduleRows=[]
    for module in ['java.logging','java.management','jdk.unsupported','java.net.http','java.xml','java.desktop','java.security.sasl','java.naming','java.rmi','java.scripting','java.transaction.xa','java.sql','jdk.httpserver','jdk.zipfs']:
        retained=next((r for r in previous['moduleRows'] if r['name']==module),None) if previous else None
        if retained:
            for r in [retained['jmod'],*retained['sources'],*retained['classes']]:assert bind(r['path'])==r
            shutil.copyfile(retained['jmod']['path'],jmods/(module+'.jmod'));moduleRows.append(retained);continue
        folders=[SOURCE/'src'/module/p/'classes' for p in ['share','unix','bsd']]
        selected={}
        for folder in folders:
            for p in folder.rglob('*.java'):selected[p.relative_to(folder).as_posix()]=p
        if module=='java.desktop':
            # Exactly the genuine JavaBeans events used by Log4j, not AWT/Swing.
            # The complete desktop implementation is not claimed or substituted.
            subset=out/'desktop-subset/module-info.java';subset.parent.mkdir();subset.write_text('module java.desktop { exports java.beans; }\n',encoding='utf8')
            selected={'module-info.java':subset,**{n:SOURCE/'src/java.desktop/share/classes/java/beans'/n for n in ['PropertyChangeEvent.java','PropertyChangeListener.java']}}
        generated=[]
        for folder in folders:
            for p in (folder.rglob('*.properties') if module=='java.logging' else []):
                target=out/'generated'/module/p.relative_to(folder).with_suffix('.java');target.parent.mkdir(parents=True,exist_ok=True)
                checked(module+'-property-'+p.stem,[JDK/'java.exe','-cp',tools,'build.tools.compileproperties.CompileProperties',p,target,'java.util.ListResourceBundle']);generated.append(target)
        files=[*selected.values(),*generated];assert files
        classes=out/'classes'/module;headers=out/'headers'/module;headers.mkdir(parents=True)
        checked('compile-'+module,[JDK/'javac.exe','--system','none','--module-path',jmods,'-source','25','-target','25','-encoding','UTF-8','-XDstringConcat=inline','-h',headers,'-d',classes,*files])
        classRows=[bind(p) for p in sorted(classes.rglob('*.class'))]
        assert classRows and all(int.from_bytes(Path(x['path']).read_bytes()[6:8],'big')==69 for x in classRows)
        if module!='java.desktop':
            for folder in folders:
                for p in folder.rglob('*'):
                    if p.is_file() and p.suffix not in ['.java','.template']:
                        target=classes/p.relative_to(folder);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
        conf=out/'conf'/module;conf.mkdir(parents=True)
        upstreamConf=SOURCE/'src'/module/'share/conf'
        if upstreamConf.is_dir():shutil.copytree(upstreamConf,conf,dirs_exist_ok=True)
        jmod=jmods/(module+'.jmod')
        checked('jmod-'+module,[JDK/'jmod.exe','create','--class-path',classes,'--target-platform','bsd-amd64','--legal-notices',legal,'--config',conf,'--date','2026-11-02T00:00:00Z',jmod])
        sourceRows=[bind(p) for p in files];sources+=sourceRows
        moduleRows.append(dict(name=module,jmod=bind(jmod),classes=classRows,sources=sourceRows,headers=[bind(p) for p in headers.glob('*.h')]))
    modules=['java.base',*[x['name'] for x in moduleRows]]
    cfg=(SOURCE/'make/conf/module-loader-map.conf').read_text(encoding='utf8')
    boot=cfg.split('BOOT_MODULES=',1)[1].split('UPGRADEABLE_PLATFORM_MODULES=',1)[0]
    bootModules=[m for m in modules if re.search(r'\b'+re.escape(m)+r'\b',boot)]
    platformModules=[m for m in modules if m not in bootModules]
    mg=SOURCE/'make/jdk/src/classes/build/tools/module/GenModuleLoaderMap.java'
    checked('compile-module-map-tool',[JDK/'javac.exe','-d',tools,mg])
    generated=out/'map-src/jdk/internal/module/ModuleLoaderMap.java';generated.parent.mkdir(parents=True)
    checked('generate-correct-loader-map',[JDK/'java.exe','-cp',tools,'build.tools.module.GenModuleLoaderMap','-boot',','.join(bootModules),'-platform',','.join(platformModules),'-o',generated,SOURCE/'src/java.base/share/classes/jdk/internal/module/ModuleLoaderMap.java'])
    extracted=out/'base';checked('extract-original-base',[JDK/'jmod.exe','extract','--dir',extracted,base['javaBaseJmod']['path']])
    mapClasses=out/'map-classes'
    checked('compile-correct-loader-map',[JDK/'javac.exe','--system','none','--module-path',jmods,'--patch-module','java.base='+os.pathsep.join([str(extracted/'classes'),str(out/'map-src')]),'-source','25','-target','25','-d',mapClasses,generated])
    family={p.relative_to(mapClasses).as_posix() for p in mapClasses.rglob('*.class')}
    assert family and all(p.startswith('jdk/internal/module/ModuleLoaderMap') for p in family)
    for relative in family:shutil.copyfile(mapClasses/relative,extracted/'classes'/relative)
    newBase=out/'java.base.jmod'
    checked('rebuild-base-loader-map',[JDK/'jmod.exe','create','--class-path',extracted/'classes','--target-platform','bsd-amd64','--libs',extracted/'lib','--config',extracted/'conf','--legal-notices',extracted/'legal','--date','2026-11-02T00:00:00Z',newBase])
    with zipfile.ZipFile(base['javaBaseJmod']['path']) as a,zipfile.ZipFile(newBase) as b:
        assert set(a.namelist())==set(b.namelist())
        changed={n for n in a.namelist() if a.read(n)!=b.read(n)}
        assert changed and changed<={'classes/'+n for n in family},changed
    shutil.copyfile(newBase,jmods/'java.base.jmod')
    # jlink's host-only BSD enum patch preserves the Windows host's real IO.
    patch=prepare(out,lambda label,c:checked(label,c))
    images=[]
    for suffix in ['a','b']:
        image=out/('image-'+suffix)
        checked('link-game-modules-'+suffix,[JDK/'jlink.exe','-J--patch-module=java.base='+str(patch),'--module-path',jmods,'--add-modules',','.join(modules),'--output',image,'--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'])
        checked('verify-image-'+suffix,[JDK/'jimage.exe','verify',image/'lib/modules']);images.append(bind(image/'lib/modules'))
    assert images[0]['sha256']==images[1]['sha256']
    result=dict(schema=1,status='source_modules_built_not_PS4_executed',outputDirectory=str(out),sourceCommit=base['sourceCommit'],baseImage=base['runtimeImage'],runtimeImage=images[0],imageDirectory=str(out/'image-a'),modules=modules,moduleRows=moduleRows,baseJmod=bind(jmods/'java.base.jmod'),bootModules=bootModules,platformModules=platformModules,onlyBaseLoaderMapChanged=True,independentImagesIdentical=True,hostClassesCopied=False,commands=commands,ps4Executed=False,minecraftExecuted=False,nativeHeadersRequireIntegration=True)
    result['fullJavaDesktopImplemented']=False;result['desktopSubset']='Unchanged PropertyChangeEvent/PropertyChangeListener only'
    report('java25-game-modules-v2.json',result)
if __name__=='__main__':main()
