from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,hashlib,os,shutil
target=ROOT/'artifacts/launcher-headless-color-2.01-v1.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/headless-color-2.26')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';tree=ROOT/'.deps/openjdk17-bsd';pin='4393b4c31a406bdf46aea1c092c1828846a5b962';relative='src/java.desktop/share/classes/java/awt/Color.java';original=tree/relative
blob=subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',tree,'rev-parse',pin+':'+relative],text=True).strip();data=original.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==blob
t=data.decode();old='''        /* ensure that the necessary native libraries are loaded */
        Toolkit.loadLibraries();
        if (!GraphicsEnvironment.isHeadless()) {
            initIDs();
        }'''
assert t.count(old)==1
new='''        // Orbis OpenGL menus need Color's Java arithmetic, not native AWT handles.
        // This patch is installed only for the native headless Fabric game VM.
        if (!Boolean.getBoolean("java.awt.headless")) {
            throw new UnsupportedOperationException("Orbis Color requires headless mode");
        }'''
source=out/'source/java/awt/Color.java';source.parent.mkdir(parents=True);source.write_text(t.replace(old,new),encoding='utf-8')
commands=[];env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True);return p.stdout
classes=out/'classes';run([jdk/'javac.exe','--patch-module','java.desktop='+str(out/'source'),'-implicit:none','-XDstringConcat=inline','-d',classes,source],'compile-pinned-headless-Color')
files=list(classes.rglob('*.class'));assert [p.relative_to(classes).as_posix()for p in files]==['java/awt/Color.class']
color=files[0];disassembly=run([jdk/'javap.exe','-p','-c',color],'inspect-no-Toolkit-or-native-init-call');clinit=disassembly[disassembly.index('static {};'):];assert 'Toolkit'not in clinit and 'GraphicsEnvironment'not in clinit and 'Method initIDs:'not in clinit
refs=out/'reference';run([jdk/'javac.exe','-d',refs,HERE/'HeadlessColorReference.java'],'compile-color-reference')
stock=run([jdk/'java.exe','-Djava.awt.headless=true','-Xverify:all','-cp',refs,'HeadlessColorReference'],'stock-JDK-color-math')
patched=run([jdk/'java.exe','--patch-module','java.desktop='+str(classes),'-Djava.awt.headless=true','-Xverify:all','-cp',refs,'HeadlessColorReference',bind(color)['sha256']],'actual-source-patch-color-math')
assert stock==patched and 'COLOR_MATH_PASS'in patched
interpreter=run([jdk/'java.exe','--patch-module','java.desktop='+str(classes),'-Djava.awt.headless=true','-Xint','-Xverify:all','-cp',refs,'HeadlessColorReference',bind(color)['sha256']],'actual-source-patch-interpreter-color-math');assert interpreter==stock
legal=out/'legal';legal.mkdir()
for name in ['LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO']:shutil.copyfile(tree/name,legal/name)
payloads={'runtime/ps4-headless-color-classes/java/awt/Color.class':bind(color)}
target.write_text(json.dumps(dict(schema=1,status='pinned_source_headless_Color_math_patch_PC_equivalent',sourceCommit=pin,upstreamBlob=blob,upstream=bind(original),source=bind(source),outputDirectory=str(out),payloads=payloads,commands=commands,reference=bind(HERE/'HeadlessColorReference.java'),onlyInitializationPolicyChanged=True,nativeAwtImplemented=False,imageIoImplemented=False,customControllerMod=False,physicalPs4Verified=False,scope='Pure Color math unchanged. Remove native Toolkit/initIDs startup only in native headless Fabric VM. No Java2D/ICC/GUI/native ImageIO capability claim.'),indent=2)+'\n');print(target)
