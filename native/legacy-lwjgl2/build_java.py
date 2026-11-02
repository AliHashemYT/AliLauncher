"""Build separate parent-native backend and child LWJGL2 API facade; never replace LWJGL3 JNI."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,zipfile,re,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def bind(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 target=HERE/('java-build'+('-'+sys.argv[1]if len(sys.argv)>1 else'')+'.json');assert not target.exists()
 out=Path('G:/OrbisCraft-Builds/legacy-lwjgl2')/datetime.now(timezone.utc).strftime('java-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ)
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 commands=[]
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True);return r.stdout
 cache=ROOT/'.deps/gradle-cache/caches/modules-2/files-2.1/org.lwjgl'
 modern={name:next((cache/name/'3.3.1').rglob(name+'-3.3.1.jar'))for name in ['lwjgl','lwjgl-glfw','lwjgl-opengl']}
 cp=os.pathsep.join(map(str,modern.values()));backend=out/'backend-classes';backend.mkdir()
 run([JDK/'javac.exe','-encoding','UTF-8','-cp',cp,'-d',backend,*sorted((HERE/'backend').rglob('*.java'))],'compile-parent-backend')
 old=HERE/'upstream/lwjgl-2.9.4-nightly-20150209.jar';child=out/'facade-classes';child.mkdir()
 run([JDK/'javac.exe','-encoding','UTF-8','-cp',os.pathsep.join([str(old),str(backend)]),'-d',child,*sorted((HERE/'facade').rglob('*.java'))],'compile-child-facade')
 retained=[]
 with zipfile.ZipFile(old)as z:
  for name in ['org/lwjgl/LWJGLException.class','org/lwjgl/opengl/DisplayMode.class','org/lwjgl/opengl/PixelFormat.class','org/lwjgl/opengl/PixelFormatLWJGL.class','org/lwjgl/opengl/ContextAttribs.class','org/lwjgl/opengl/Drawable.class','org/lwjgl/opengles/ContextAttribs.class']:
   b=z.read(name);p=child/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);retained.append(dict(name=name,sha256=hashlib.sha256(b).hexdigest()))
 def jar(classes,name):
  p=out/name
  with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED)as z:
   for f in sorted(classes.rglob('*.class')):z.writestr(zipfile.ZipInfo(f.relative_to(classes).as_posix(),(2026,10,25,0,0,0)),f.read_bytes())
   z.writestr('META-INF/licenses/LWJGL-2-LICENSE.txt',(HERE/'upstream/LWJGL-2-LICENSE.txt').read_bytes())
  return p
 parentJar=jar(backend,'orbiscraft-lwjgl2-platform-backend.jar');facadeJar=jar(child,'orbiscraft-lwjgl2-platform-facade.jar')
 classes=['org.lwjgl.opengl.Display','org.lwjgl.input.Keyboard','org.lwjgl.input.Mouse','org.lwjgl.input.Cursor','org.lwjgl.Sys','org.lwjgl.LWJGLUtil']
 def surface(path,c):
  t=run([JDK/'javap.exe','-public','-s','-classpath',path,c],('api-original-'if path==old else 'api-facade-')+c.replace('.','_'))
  rows=[];lines=t.splitlines()
  for i,line in enumerate(lines):
   if 'descriptor:'in line and i and ('public 'in lines[i-1]):rows.append((re.sub(r'\b(?:final|synchronized|native|abstract)\s+','',lines[i-1].strip()).split(' throws ')[0].rstrip(';'),line.strip()))
  return set(rows)
 compatibility={}
 for c in classes:
  a=surface(old,c);b=surface(facadeJar,c);missing=sorted(a-b);assert not missing,(c,missing);compatibility[c]=dict(originalPublicMembers=len(a),allOriginalDescriptorsPresent=True)
 natives=[next((cache/name/'3.3.1').rglob(name+'-3.3.1-natives-windows.jar'))for name in modern]
 host=run([JDK/'java.exe','-Dps4java.legacy.hidden=true','-cp',os.pathsep.join([str(parentJar),*map(str,modern.values()),*map(str,natives)]),'org.ps4java.legacy.LegacyCompatibilityProbe'],'execute-hidden-host-fixed-function')
 assert 'ORBIS_LEGACY_FIXED_FUNCTION_PASS'in host
 run([JDK/'javac.exe','-cp',os.pathsep.join([str(backend),*map(str,modern.values())]),'-d',backend,HERE/'reference/LegacyPlatformReference.java'],'compile-child-facade-input-reference')
 facadeInput=run([JDK/'java.exe','-Dps4java.legacy.hidden=true','-cp',os.pathsep.join([str(backend),*map(str,modern.values()),*map(str,natives)]),'org.ps4java.legacy.LegacyPlatformReference',facadeJar,old],'execute-child-facade-input-reference')
 assert 'ORBIS_LEGACY_PLATFORM_REFERENCE_PASS'in facadeInput
 result=dict(schema=1,status='parent_child_API_compiled_and_actual_host_fixed_function_readback_passed',outputDirectory=str(out),parentBackend=bind(parentJar),childFacade=bind(facadeJar),upstreamLWJGL2=bind(old),upstreamModernLibraries={k:bind(v)for k,v in modern.items()},unmodifiedLWJGL2Classes=retained,publicAPI=compatibility,hostFixedFunctionOutput=host,hostChildInputOutput=facadeInput,commands=commands,sources=[bind(p)for d in ['backend','facade']for p in sorted((HERE/d).rglob('*.java'))],consoleTested=False,physicalPS4InputVerified=False,physicalPS4CompatibilityGLVerified=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
