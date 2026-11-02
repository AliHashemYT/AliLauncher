"""Compile pinned OpenJDK image/type APIs; preserve every existing image class."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,shutil,subprocess,zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8';SOURCE=ROOT/'.deps/openjdk17-bsd';PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
def binding(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 target=ROOT/'artifacts/java-minecraft-world-image-v2.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/java-minecraft-world-image-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 oldp=ROOT/'artifacts/java-minecraft-text-image-v2.json';old=json.loads(oldp.read_text());inputs={};commands=[]
 def bind(p,expected=None):
  v=binding(p)
  if expected:assert v==expected,str(p)
  assert v['path'] not in inputs or inputs[v['path']]==v;inputs[v['path']]=v;return v
 bind(__file__);bind(oldp)
 env=dict(os.environ)
 for n in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(n,None)
 def run(c,name):
  c=list(map(str,c));bind(c[0]);r=subprocess.run(c,cwd=out,env=env,capture_output=True,text=True,errors='replace',timeout=300);log=out/(name+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert r.returncode==0,str(log);return r.stdout
 jmods=out/'jmods';jmods.mkdir();classes=out/'classes';selected=out/'source';selected.mkdir();sources=[]
 for n,row in old['moduleArchives'].items():bind(row['path'],row);shutil.copyfile(row['path'],jmods/(n+'.jmod'))
 # Resolve real API types in batches, including all image/geometry interfaces
 # and ImageIO SPI/streams. Native AWT/Java2D execution is a separate capability.
 folders=('java/awt/image','java/awt/geom','java/awt/color','javax/imageio')
 files=[]
 for folder in folders:files.extend((SOURCE/'src/java.desktop/share/classes'/folder).rglob('*.java'))
 for name in ('Image','Shape','Transparency','Rectangle','Point','Dimension','Graphics','Graphics2D','Color','Font','Paint','Stroke','Composite','CompositeContext','RenderingHints','BasicStroke','AlphaComposite','GradientPaint','MultipleGradientPaint','LinearGradientPaint','RadialGradientPaint','TexturePaint','AWTError','AWTException','ImageCapabilities','DisplayMode','GraphicsConfiguration','GraphicsDevice','GraphicsEnvironment','PrintGraphics','Stroke','Polygon'):
  files.append(SOURCE/'src/java.desktop/share/classes/java/awt'/(name+'.java'))
 files=sorted(set(files));tree=subprocess.check_output(['git','-c','safe.directory='+str(SOURCE),'-C',SOURCE,'ls-tree','-r',PIN,'src/java.desktop/share/classes'],text=True)
 expected={line.split('\t')[1]:line.split()[2] for line in tree.splitlines()}
 for p in files:
  rel=p.relative_to(SOURCE).as_posix();data=p.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==expected[rel]
  bind(p);copy=selected/p.relative_to(SOURCE/'src/java.desktop/share/classes');copy.parent.mkdir(parents=True,exist_ok=True);content=p.read_text()
  if p.name=='ImageIO.java':
   anchor='    private static final IIORegistry theRegistry =\n        IIORegistry.getDefaultInstance();'
   assert content.count(anchor)==1
   content=content.replace(anchor,'''    // Orbis has no Java2D/AWT native ImageIO provider yet. Expose that capability
    // as a checked codec error; Minecraft can omit its optional status icon.
    // Game textures and world thumbnails continue through actual LWJGL/STB.
    private static final boolean ORBIS_NO_PROVIDER =
        Boolean.getBoolean("ps4java.imageio.unavailable") || "Orbis".equals(System.getProperty("os.name"));
    private static final IIORegistry theRegistry =
        ORBIS_NO_PROVIDER ? null : IIORegistry.getDefaultInstance();
    private static void requireNativeProvider() throws IIOException {
        if (ORBIS_NO_PROVIDER) throw new IIOException("Orbis native AWT/ImageIO codec provider is unavailable");
    }''')
   import re
   # Guard checked-IOException entry points before any AppContext/native use.
   expression=r'(public static (?:BufferedImage read|boolean write|ImageInputStream createImageInputStream|ImageOutputStream createImageOutputStream)\([^{{]*?throws IOException\s*\{{)'
   content,count=re.subn(expression,lambda m:m[1]+'\n        requireNativeProvider();',content,flags=re.S)
   assert count==9,count
  copy.write_text(content);bind(copy);sources.append(copy)
 rsp=out/'compile.rsp';c=['--system',str(JDK),'--patch-module','java.desktop='+str(selected),'-implicit:none','-XDstringConcat=inline','-d',str(classes),*[str(p) for p in sources]]
 rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in c)+'\n');bind(rsp);run([JDK/'bin/javac.exe','@'+str(rsp)],'compile-pinned-image-types')
 added=sorted(p.relative_to(classes).as_posix() for p in classes.rglob('*.class'))
 with zipfile.ZipFile(jmods/'java.desktop.jmod') as z:
  for n in z.namelist():
   if n.startswith('classes/') and n.endswith('.class') and n!='classes/module-info.class':
    p=classes/n[8:]
    if p.exists():assert p.read_bytes()==z.read(n),'Existing Java class differs: '+n
    else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
 descriptor=out/'module-info.java';descriptor.write_text('module java.desktop { exports java.beans; exports javax.sound.sampled; exports java.awt.font; exports java.awt; exports java.awt.image; exports java.awt.color; exports java.awt.geom; exports javax.imageio; exports javax.imageio.event; exports javax.imageio.metadata; exports javax.imageio.spi; exports javax.imageio.stream; requires java.xml; }\n');bind(descriptor)
 run([JDK/'bin/javac.exe','--system','none','--module-path',jmods,'--patch-module','java.desktop='+str(classes),'-d',classes,descriptor],'compile-target-module-descriptor')
 legal=out/'legal';legal.mkdir()
 for n in ('LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO'):bind(SOURCE/n);shutil.copyfile(SOURCE/n,legal/n)
 desktop=out/'java.desktop.jmod';run([JDK/'bin/jmod.exe','create','--class-path',classes,'--target-platform','freebsd-amd64','--module-version','17.0.20','--legal-notices',legal,'--date','2026-07-21T00:00:00Z',desktop],'create-source-desktop-module');shutil.copyfile(desktop,jmods/'java.desktop.jmod')
 for suffix in ('a','b'):
  run([JDK/'bin/jlink.exe','--module-path',jmods,'--add-modules',','.join(old['bootstrapModules']+old['platformModules']),'--output',out/('image-'+suffix),'--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'],'link-'+suffix)
  run([JDK/'bin/jimage.exe','verify',out/('image-'+suffix)/'lib/modules'],'verify-'+suffix)
 image=bind(out/'image-a/lib/modules');assert image['sha256']==bind(out/'image-b/lib/modules')['sha256']
 result=dict(schema=1,status='pinned_source_image_type_batch_compiled',outputDirectory=str(out),sourceCommit=PIN,previousBuild=bind(oldp),runtimeImage=image,bootstrapModules=old['bootstrapModules'],platformModules=old['platformModules'],moduleArchives={p.stem:bind(p) for p in sorted(jmods.glob('*.jmod'))},desktopJmod=bind(desktop),classFiles=[bind(p) for p in sorted(classes.rglob('*.class'))],addedClassNames=added,hostClassesCopied=False,independentlyLinkedImagesIdentical=True,existingDesktopClassBytesPreserved=True,fullJavaDesktopImplemented=False,nativeAwtImplemented=False,optionalIconCodecFailsWithCheckedIOException=True,imageIoSourcePatch='Source-derived ImageIO static registry and nine checked-I/O entry points fail explicitly when Orbis native provider is unavailable; no fake decoded image or write success.',consoleTested=False,nativeGameplayVerified=False,commands=commands,inputs=list(inputs.values()))
 target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),image=image,addedClasses=len(added))),flush=True)
if __name__=='__main__':main()
