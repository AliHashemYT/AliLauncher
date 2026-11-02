"""Build a source-bound ZipFS read-only pool and narrow upstream Fabric root hook."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,hashlib,zipfile,shutil,os
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
target=ROOT/'artifacts/fabric-resource-pool-1.94-v1.json';assert not target.exists()
out=Path('H:/PS4-Java-Builds/fabric-resource-pool-1.94')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:d=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=d)
commands=[];jdk=ROOT/'.deps/jdk-17.0.16+8/bin'
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert not p.returncode,str(log);print(label+' passed',flush=True)
original=ROOT/'.deps/openjdk17-bsd/src/jdk.zipfs/share/classes/jdk/nio/zipfs/ZipFileSystem.java'
source=out/'source/jdk/nio/zipfs';source.mkdir(parents=True)
t=original.read_text();marker='        // default encoding for name/comment';assert t.count(marker)==1
t=t.replace(marker,'        boolean orbisPool = Boolean.TRUE.equals(env.get("orbis.readOnlyPool"));\n        if(orbisPool && isTrue(env,"create"))throw new IllegalArgumentException("Read-only archive pool cannot create files");\n'+marker)
assert t.count('this.readOnly = !writeable;')==1;t=t.replace('this.readOnly = !writeable;','this.readOnly = orbisPool || !writeable;')
assert t.count('this.ch = Files.newByteChannel(zfpath, READ);')==1;t=t.replace('this.ch = Files.newByteChannel(zfpath, READ);','this.ch = orbisPool ? new OrbisReadOnlyChannel(zfpath) : Files.newByteChannel(zfpath, READ);')
(source/'ZipFileSystem.java').write_text(t);shutil.copyfile(HERE/'OrbisReadOnlyChannel.java',source/'OrbisReadOnlyChannel.java')
image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text());jmods=Path(image['outputDirectory'])/'jmods';classes=out/'zipfs-classes'
run([jdk/'javac.exe','--system','none','--module-path',jmods,'--add-modules','jdk.zipfs','--patch-module','jdk.zipfs='+str(out/'source'),'-XDstringConcat=inline','-d',classes,*source.glob('*.java')],'compile-pinned-ZipFS-read-only-channel-pool')
oldSeedPath=ROOT/'artifacts/native-fabric-seed-1.87-v3.json';old=json.loads(oldSeedPath.read_text());tree=out/'package/runtime/fabric';shutil.copytree(Path(old['packageRoot'])/'runtime/fabric',tree)
loader=tree/'fabric-loader-0.16.14-orbis.1.jar';before=bind(loader)
with zipfile.ZipFile(loader)as z:expected=hashlib.sha256(z.read('net/fabricmc/loader/impl/ModContainerImpl.class')).hexdigest()
cp=os.pathsep.join(map(str,tree.glob('asm*.jar')));patchClasses=out/'patch-classes'
run([jdk/'javac.exe','-cp',cp,'-d',patchClasses,HERE/'PatchModRoots.java'],'compile-narrow-loader-root-hook')
patched=tree/'fabric-loader-0.16.14-orbis.2.jar'
run([jdk/'java.exe','-cp',str(patchClasses)+os.pathsep+cp,'org.ps4java.fabric.PatchModRoots',loader,patched,expected],'patch-only-ModContainer-resource-root')
with zipfile.ZipFile(loader)as a,zipfile.ZipFile(patched)as b:
 assert a.namelist()==b.namelist()
 changed=[n for n in a.namelist()if a.read(n)!=b.read(n)];assert changed==['net/fabricmc/loader/impl/ModContainerImpl.class'],changed
loader.unlink() # only the fresh copied staging tree, never console/cache/original seed
(tree/'SOURCE-NOTICE-resource-pool.txt').write_text('Fabric Loader0.16.14: upstream Apache-2.0; existing Orbis Knot patch retained. Additional guarded ModContainerImpl resource-root hook uses read-only bounded ZipFS channels. Original JAR code sources, mod IDs, versions and Mixin remain. No replacement controller mod.\n')
files=[dict(packagePath='runtime/fabric/'+p.relative_to(tree).as_posix(),**bind(p))for p in sorted(tree.rglob('*'))if p.is_file()]
payloads={'runtime/ps4-zipfs-pool-classes/'+p.relative_to(classes).as_posix():bind(p)for p in sorted(classes.rglob('*.class'))}
legal=out/'legal';legal.mkdir()
for n in ['LICENSE','ASSEMBLY_EXCEPTION','ADDITIONAL_LICENSE_INFO']:shutil.copyfile(ROOT/'.deps/openjdk17-bsd'/n,legal/n)
result=dict(schema=1,status='source_compiled_read_only_mod_resource_pool_candidate',outputDirectory=str(out),packageRoot=str(out/'package'),files=files,payloads=payloads,baseSeed=bind(oldSeedPath),upstreamZipFsSource=bind(original),patchedSource=bind(source/'ZipFileSystem.java'),poolSource=bind(HERE/'OrbisReadOnlyChannel.java'),loaderPatchSource=bind(HERE/'PatchModRoots.java'),originalLoader=before,patchedLoader=bind(patched),changedLoaderEntries=changed,commands=commands,physicalPs4Verified=False,sourcePolicy='Explicit environment opt-in. Only Fabric game VM receives jdk.zipfs patch. No change to engine VM/image, authentication/Vanilla ZipFS, writable ZIP, native sockets or mods.',legal=[bind(p)for p in legal.iterdir()])
target.write_text(json.dumps(result,indent=2)+'\n');print(target)
