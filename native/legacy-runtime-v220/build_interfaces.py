"""Compile typed API bridges; proprietary client only read for reference coverage."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json,os,zipfile,hashlib,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
 generated=Path(sys.argv[1]);g=json.loads((generated/'generation.json').read_text());assert not g['unmappedReferencedMethods']
 modern=Path(sys.argv[2]);out=Path('G:/OrbisCraft-Builds/legacy189-interfaces')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 modernjars=list(modern.glob('lwjgl*.jar'));platform=json.loads((ROOT/'native/legacy-lwjgl2/java-build-v4.json').read_text());supp=json.loads((ROOT/'native/legacy-lwjgl2/supplement-build-v2.json').read_text());cp=os.pathsep.join(map(str,[*modernjars,platform['parentBackend']['path'],supp['parentBackend']['path']]))
 env=dict(os.environ)
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 commands=[]
 def run(c,label):
  c=list(map(str,c));rsp=out/(label+'.rsp');rsp.write_text('\n'.join(subprocess.list2cmdline([v])for v in c[1:])+'\n');r=subprocess.run([c[0],'@'+str(rsp)],env=env,capture_output=True,text=True,errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);print(label+' passed',flush=True)
 parent=out/'parent-classes';child=out/'child-classes';parent.mkdir();child.mkdir()
 run([JDK/'javac.exe','-encoding','UTF-8','-cp',cp,'-d',parent,*sorted((generated/'parent').glob('*.java'))],'compile-parent-typed-GL-AL-BufferUtils')
 run([JDK/'javac.exe','-encoding','UTF-8','-cp',os.pathsep.join([str(parent),g['upstreamLwjgl2']['path'],platform['childFacade']['path']]),'-d',child,*sorted((generated/'child').glob('*.java'))],'compile-child-LWJGL2-typed-API')
 def jar(classes,name):
  p=out/name
  with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED)as z:
   for f in sorted(classes.rglob('*.class')):z.writestr(zipfile.ZipInfo(f.relative_to(classes).as_posix(),(2026,10,25,0,0,0)),f.read_bytes())
   z.writestr('META-INF/licenses/LWJGL-2-LICENSE.txt',(ROOT/'native/legacy-lwjgl2/upstream/LWJGL-2-LICENSE.txt').read_bytes())
  return bind(p)
 result=dict(schema=1,status='typed_legacy_API_compiled_not_native_PS4_verified',generation=bind(generated/'generation.json'),platform=bind(ROOT/'native/legacy-lwjgl2/java-build-v4.json'),supplement=bind(ROOT/'native/legacy-lwjgl2/supplement-build-v2.json'),parentBackend=jar(parent,'orbiscraft-lwjgl2-typed-backend.jar'),childFacade=jar(child,'orbiscraft-lwjgl2-typed-facade.jar'),commands=commands,physicalPS4Verified=False,source=bind(__file__),outputDirectory=str(out))
 target=HERE/'interfaces-build.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
