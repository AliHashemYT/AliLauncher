"""Compile genuine legacy OpenAL lifecycle and headless image integrations as separate payloads."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,zipfile,sys,re
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def bind(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 target=HERE/('supplement-build'+('-'+sys.argv[1]if len(sys.argv)>1 else'')+'.json');assert not target.exists()
 out=Path('G:/OrbisCraft-Builds/legacy-lwjgl2')/datetime.now(timezone.utc).strftime('supplement-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);env=dict(os.environ)
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 env['ALSOFT_DRIVERS']='null';commands=[]
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True);return r.stdout
 cache=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/org.lwjgl';names=['lwjgl','lwjgl-openal','lwjgl-stb'];modern={name:next((cache/name/'3.3.1').rglob(name+'-3.3.1.jar'))for name in names};cp=os.pathsep.join(map(str,modern.values()));parent=out/'parent-classes';parent.mkdir()
 sources=sorted((HERE/'audio/backend').rglob('*.java'))+sorted((HERE/'headless-images/backend').rglob('*.java'))+sorted((HERE/'headless-images/java').rglob('*.java'))
 run([JDK/'javac.exe','-encoding','UTF-8','-cp',cp,'-d',parent,*sources],'compile-parent-audio-and-images')
 old=HERE/'upstream/lwjgl-2.9.4-nightly-20150209.jar';child=out/'child-classes';child.mkdir();facade=sorted((HERE/'audio/facade').rglob('*.java'));run([JDK/'javac.exe','-encoding','UTF-8','-cp',os.pathsep.join([str(old),str(parent)]),'-d',child,*facade],'compile-legacy-audio-lifecycle')
 # AL errors use only the upstream exception class, whose binary is retained unchanged.
 with zipfile.ZipFile(old)as z:
  p=child/'org/lwjgl/LWJGLException.class';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read('org/lwjgl/LWJGLException.class'))
 def jar(classes,name):
  p=out/name
  with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED)as z:
   for f in sorted(classes.rglob('*.class')):z.writestr(zipfile.ZipInfo(f.relative_to(classes).as_posix(),(2026,10,25,0,0,0)),f.read_bytes())
   z.writestr('META-INF/licenses/LWJGL-2-LICENSE.txt',(HERE/'upstream/LWJGL-2-LICENSE.txt').read_bytes())
  return p
 parentJar=jar(parent,'orbiscraft-legacy-audio-images-backend.jar');childJar=jar(child,'orbiscraft-lwjgl2-audio-facade.jar')
 api={}
 for c in ['AL','ALC10','ALC11','ALCdevice','ALCcontext']:
  def surface(jar,label):
   s=run([JDK/'javap.exe','-s','-public','-classpath',jar,'org.lwjgl.openal.'+c],'api-'+label+'-'+c).splitlines();return set((re.sub(r'\b(?:final|synchronized|native|abstract)\s+','',s[i-1].strip()).split(' throws ')[0].rstrip(';'),x.strip())for i,x in enumerate(s)if i and'descriptor:'in x and'public 'in s[i-1])
  original=surface(old,'original');actual=surface(childJar,'facade');assert not original-actual,(c,original-actual);api[c]=dict(publicOriginalMembers=len(original),allOriginalDescriptorsPresent=True)
 refs=out/'reference-classes';refs.mkdir();run([JDK/'javac.exe','-cp',os.pathsep.join([str(parent),*map(str,modern.values())]),'-d',refs,*sorted((HERE/'audio/reference').glob('*.java')),*sorted((HERE/'headless-images/reference').glob('*.java'))],'compile-references')
 natives=[next((cache/name/'3.3.1').rglob(name+'-3.3.1-natives-windows.jar'))for name in names];runtime=os.pathsep.join([str(refs),str(parentJar),*map(str,modern.values()),*map(str,natives)])
 results={};results['images']=run([JDK/'java.exe','-cp',runtime,'org.ps4java.legacy.LegacyImagesReference'],'execute-real-STB-roundtrip-alpha-scale');results['audio']=run([JDK/'java.exe','-cp',runtime,'org.ps4java.legacy.LegacyAudioReference',childJar,old],'execute-real-OpenAL-lifecycle-and-playback-state')
 remaps={n:'org/ps4java/legacy/image/'+n.rsplit('/',1)[-1]for n in ['java/awt/Image','java/awt/Graphics','java/awt/image/BufferedImage','java/awt/image/RenderedImage','java/awt/image/WritableRaster','java/awt/image/DataBuffer','java/awt/image/DataBufferInt','java/awt/image/ImageObserver','javax/imageio/ImageIO']}
 receipt=dict(schema=1,status='legacy_OpenAL_lifecycle_and_headless_images_host_native_passed',parentBackend=bind(parentJar),childFacade=bind(childJar),sources=[bind(p)for p in sources+facade],legacyPublicAPI=api,requiredImageClassRemaps=remaps,results=results,commands=commands,consoleTested=False,physicalAudioVerified=False,physicalTextureLoadingVerified=False,hostAudioDriver='OpenAL Soft null backend, source playback state verified; audible playback not claimed')
 target.write_text(json.dumps(receipt,indent=2)+'\n');print(target)
if __name__=='__main__':main()
