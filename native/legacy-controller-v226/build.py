"""Compile only our LWJGL 2 platform adapter. No upstream mod/game files are packaged."""
from pathlib import Path
import datetime,hashlib,json,os,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def bind(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 out=Path('G:/OrbisCraft-Builds/legacy-controller-2.26')/('run-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));out.mkdir(parents=True)
 base=json.loads((ROOT/'artifacts/launcher-legacy-payloads-2.22-v2.json').read_text());old=json.loads(Path('G:/OrbisCraft-Builds/legacy189-host-world/run-20261026T164753653241Z/receipt.json').read_text())
 cp=[r['path']for r in old['classpath']]+[r['path']for r in old['childFacades']]
 env=os.environ.copy()
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS']:env.pop(k,None)
 jdk=ROOT/'.deps/jdk-17.0.16+8/bin';commands=[];payload={}
 for name in ['backend','facade']:
  sources=sorted((HERE/name).rglob('*.java'));classes=out/(name+'-classes');classes.mkdir()
  cmd=[str(jdk/'javac.exe'),'--release','8','-encoding','UTF-8','-cp',os.pathsep.join(cp),'-d',str(classes),*map(str,sources)]
  r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',env=env);log=out/(name+'.log');log.write_text(r.stdout+r.stderr,encoding='utf8');assert r.returncode==0,str(log);commands.append(dict(command=cmd,exitCode=r.returncode,log=bind(log)))
  jar=out/(name+'.jar');subprocess.run([str(jdk/'jar.exe'),'--create','--date','2026-10-26T00:00:00Z','--file',str(jar),'-C',str(classes),'.'],check=True,env=env)
  cp.insert(0,str(jar));payload['runtime/legacy189/controller-'+name+'.jar']=bind(jar)
 receipt=dict(schema=1,payloads=payload,sources=[bind(p)for p in HERE.rglob('*.java')],commands=commands,upstreamModBundled=False,physicalPS4Verified=False,outputDirectory=str(out))
 target=ROOT/'artifacts/launcher-legacy-controller-2.26-v1.json';target.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8');print(target)
if __name__=='__main__':main()
