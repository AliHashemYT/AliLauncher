"""Add source-built SQL/JNDI/DNS APIs to the frozen Orbis image, retaining old bytes."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import subprocess,json,shutil,os,hashlib,zipfile

def main():
 target=ROOT/'artifacts/launcher-modules-1.89-v3.json';assert not target.exists()
 oldp=ROOT/'artifacts/launcher-modules-1.89-v2.json';old=json.loads(oldp.read_text())
 src=ROOT/'.deps/openjdk17-bsd';jdk=ROOT/'.deps/jdk-17.0.16+8';pin=old['sourceCommit']
 out=Path('H:/PS4-Java-Builds/launcher-modules-1.89')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 jmods=out/'jmods';jmods.mkdir();commands=[];inputs=[];compiled={}
 env=dict(os.environ)
 for k in ['CLASSPATH','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS']:env.pop(k,None)
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=240);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);print(label+' passed',flush=True)
 for n,row in old['moduleArchives'].items():assert bind(row['path'])==row;shutil.copyfile(row['path'],jmods/(n+'.jmod'))
 modules=['jdk.naming.dns']
 for name in modules:
  folder=src/'src'/name/'share/classes';selected=out/'source'/name;classes=out/'classes'/name;selected.mkdir(parents=True)
  tree=subprocess.check_output(['git','-c','safe.directory='+str(src),'-C',str(src),'ls-tree','-r',pin,folder.relative_to(src).as_posix()],text=True)
  blobs={line.split('\t')[1]:line.split()[2] for line in tree.splitlines()}
  files=[]
  for p in sorted(folder.rglob('*.java')):
   data=p.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==blobs[p.relative_to(src).as_posix()]
   inputs.append(bind(p));q=selected/p.relative_to(folder);q.parent.mkdir(parents=True,exist_ok=True);t=p.read_text()
   if p.name=='DnsContextFactory.java':
    needle='        return urlToContext(getInitCtxUrl(env), env);';assert t.count(needle)==1
    t=t.replace(needle,'''        // Application-only explicit resolver; do not consult/change firmware DNS.
        String server=System.getProperty("ps4java.dns.server", "");
        Object provider=env.get(Context.PROVIDER_URL);
        if (!server.isEmpty() && (provider == null || "dns:".equals(provider) || "dns:///".equals(provider))) {
            if (!server.matches("[0-9]{1,3}(\\\\.[0-9]{1,3}){3}"))
                throw new ConfigurationException("Invalid application DNS server");
            Hashtable<Object,Object> copy=new Hashtable<>(env);
            copy.put(Context.PROVIDER_URL,"dns://"+server+"/");
            copy.putIfAbsent("com.sun.jndi.dns.timeout.initial","1500");
            copy.putIfAbsent("com.sun.jndi.dns.timeout.retries","2");
            env=copy;
        }
'''+needle)
   q.write_text(t);files.append(q)
  # Source compilation against public JDK signatures, never copy desktop bytecode.
  rsp=out/(name+'.rsp');args=['--system','none','--module-path',str(jmods),'--patch-module',name+'='+str(selected),'-implicit:none','-XDstringConcat=inline','-d',str(classes),*map(str,files)]
  rsp.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in args)+'\n')
  run([jdk/'bin/javac.exe','@'+str(rsp)],'compile-'+name)
  (jmods/(name+'.jmod')).unlink() # Only the verified copy in this newly-created output.
  run([jdk/'bin/jmod.exe','create','--class-path',classes,'--target-platform','freebsd-amd64','--module-version','17.0.20','--date','2026-10-23T00:00:00Z',jmods/(name+'.jmod')],'archive-'+name)
  compiled[name]=str(classes)
 allmods=list(dict.fromkeys(old['allModules']+modules))
 for suffix in ['a','b']:
  run([jdk/'bin/jlink.exe','--module-path',jmods,'--add-modules',','.join(allmods),'--output',out/('image-'+suffix),'--endian','little','--disable-plugin','generate-jli-classes','--no-man-pages','--no-header-files'],'link-'+suffix)
  run([jdk/'bin/jimage.exe','verify',out/('image-'+suffix)/'lib/modules'],'verify-'+suffix)
 image=bind(out/'image-a/lib/modules');assert image['sha256']==bind(out/'image-b/lib/modules')['sha256']
 # Extract both images and check every inherited class/resource, excluding generated metadata.
 import tempfile
 comparison=Path(tempfile.mkdtemp(prefix='orbiscraft-image-189-'))
 for label,path in [('old',old['runtimeImage']['path']),('new',image['path'])]:run([jdk/'bin/jimage.exe','extract','--dir',comparison/label,path],'extract-'+label)
 retained=0
 for p in (comparison/'old').rglob('*'):
  if not p.is_file():continue
  rel=p.relative_to(comparison/'old')
  if str(rel).replace('\\','/').startswith('java.base/jdk/internal/module/SystemModules')or p.name=='_the.java.base_batch'or rel.as_posix()=='jdk.naming.dns/com/sun/jndi/dns/DnsContextFactory.class':continue
  assert (comparison/'new'/rel).read_bytes()==p.read_bytes(),str(rel);retained+=1
 result=dict(schema=1,status='source_modules_built_not_console_verified',runtimeImage=image,outputDirectory=str(out),previousImage=bind(oldp),sourceCommit=pin,addedModules=modules,allModules=allmods,moduleArchives={p.stem:bind(p)for p in jmods.glob('*.jmod')},compiledClasses={**old['compiledClasses'],**compiled},comparisonDirectory=str(comparison),commands=commands,sourceInputs=inputs,inheritedFilesBytePreserved=retained,hostClassesCopied=False,consoleTested=False)
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
