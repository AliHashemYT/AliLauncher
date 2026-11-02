"""Pinned OpenJDK pure geometry API: remove only native desktop initialization."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,hashlib,os,shutil
out=Path('G:/OrbisCraft-Builds/headless-geometry-2.26')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
target=ROOT/'artifacts/launcher-headless-geometry-2.26-v1.json';assert not target.exists();tree=ROOT/'.deps/openjdk17-bsd';pin='4393b4c31a406bdf46aea1c092c1828846a5b962';jdk=ROOT/'.deps/jdk-17.0.16+8/bin';commands=[];sources=[];env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=180);p=out/(label+'.log');p.write_text(r.stdout+r.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);print(label+' passed',flush=True);return r.stdout
old='''        /* ensure that the necessary native libraries are loaded */
        Toolkit.loadLibraries();
        if (!GraphicsEnvironment.isHeadless()) {
            initIDs();
        }'''
for name in ['Dimension','Rectangle','Insets']:
 relative='src/java.desktop/share/classes/java/awt/'+name+'.java';original=tree/relative;data=original.read_bytes().replace(b'\r\n',b'\n');blob=subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',str(tree),'rev-parse',pin+':'+relative],text=True).strip();assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==blob
 text=data.decode();assert text.count(old)==1
 replacement='        // Orbis uses only Java geometry values, never native AWT handles.\n        if (!Boolean.getBoolean("java.awt.headless")) {\n            throw new UnsupportedOperationException("Orbis geometry requires headless mode");\n        }'
 text=text.replace(old,replacement).replace('import java.beans.Transient;\n','').replace('    @Transient\n','');p=out/'source/java/awt'/(name+'.java');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf8');sources.append(dict(upstream=bind(original),upstreamBlob=blob,patched=bind(p)))
image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());classes=out/'classes';run([jdk/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.desktop','--patch-module','java.desktop='+str(out/'source'),'-implicit:none','-XDstringConcat=inline','-d',classes,*[r['patched']['path']for r in sources]],'compile-against-actual-Orbis-jmods')
assert sorted(p.name for p in classes.rglob('*.class'))==['Dimension.class','Insets.class','Rectangle.class']
for p in classes.rglob('*.class'):
 dis=run([jdk/'javap.exe','-p','-c',p],'inspect-'+p.stem);clinit=dis[dis.index('static {};'):];assert 'Toolkit'not in clinit and 'GraphicsEnvironment'not in clinit and 'Method initIDs:'not in clinit
ref=HERE/'HeadlessGeometryReference.java';refs=out/'reference';run([jdk/'javac.exe','-d',refs,ref],'compile-pure-geometry-reference');stock=run([jdk/'java.exe','-Djava.awt.headless=true','-Xverify:all','-cp',refs,'HeadlessGeometryReference'],'stock-geometry')
fixture=out/'fixture/java/awt/Toolkit.java';fixture.parent.mkdir(parents=True);fixture.write_text('package java.awt;public class Toolkit {public static void loadLibraries(){throw new NoClassDefFoundError("java/awt/Toolkit reference unavailable");}}');fixtureClasses=out/'fixture-classes';run([jdk/'javac.exe','--patch-module','java.desktop='+str(out/'fixture'),'-d',fixtureClasses,fixture],'compile-unavailable-toolkit-reference')
for mode in ['-Xint','-XX:TieredStopAtLevel=1']:
 text=run([jdk/'java.exe','--patch-module','java.desktop='+str(classes)+os.pathsep+str(fixtureClasses),'-Djava.awt.headless=true',mode,'-Xverify:all','-cp',refs,'HeadlessGeometryReference'],'native-geometry-'+('interpreter'if mode=='-Xint'else'C1'));assert text==stock
legal=out/'legal';legal.mkdir()
for n in ['LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO']:shutil.copyfile(tree/n,legal/n)
payloads={'runtime/legacy189/headless-geometry/'+p.relative_to(classes).as_posix():bind(p)for p in classes.rglob('*.class')}
report=dict(schema=1,status='pinned_Java_geometry_no_native_AWT_initialization_PC_math_equivalent',sources=sources,sourceCommit=pin,outputDirectory=str(out),classes=str(classes),payloads=payloads,commands=commands,reference=bind(ref),scope='Only legacy game process. Existing bootstrap image, native Point and all geom algorithm bodies retained. No desktop toolkit/window/widget implementation.',nativeAwtImplemented=False,beanTransientAnnotationsOmitted=True,physicalPS4Verified=False)
target.write_text(json.dumps(report,indent=2)+'\n');print(target)
