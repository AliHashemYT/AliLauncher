"""Bound idle read descriptors without changing ZIP parsing or signed-JAR checks."""
from common import ROOT,HERE,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,shutil,os

target=ROOT/'artifacts/launcher-archive-pool-1.99-v2.json';assert not target.exists()
out=Path('G:/OrbisCraft-Builds/launcher-archive-pool-2.24')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
original=ROOT/'.deps/openjdk17-bsd/src/java.base/share/classes/java/util/zip/ZipFile.java'
source=out/'source/java/util/zip';source.mkdir(parents=True)
t=original.read_text(encoding='utf-8');changes=[]
def replace(before,after):
 global t
 assert t.count(before)==1,before;t=t.replace(before,after);changes.append(dict(before=before,after=after))
replace('private RandomAccessFile zfile;','private RandomAccessFile zfile;\n        private OrbisZipArchive orbisArchive;')
replace('''            } else {
                this.zfile = new RandomAccessFile(key.file, "r");
            }
            try {''','''            } else if (Boolean.getBoolean("ps4java.zipfile.pool.enabled")) {
                this.orbisArchive = new OrbisZipArchive(key.file);
            } else {
                this.zfile = new RandomAccessFile(key.file, "r");
            }
            try {''')
replace('''                    this.zfile.close();
                } catch (IOException xx) {}''','''                    if (orbisArchive != null) orbisArchive.close(); else this.zfile.close();
                } catch (IOException xx) { x.addSuppressed(xx); }''')
replace('''            zfile.close();
            zfile = null;''','''            if (orbisArchive != null) { orbisArchive.close(); orbisArchive = null; }
            else zfile.close();
            zfile = null;''')
replace('''            synchronized (zfile) {
                zfile.seek(pos);
                int N = len;''','''            if (orbisArchive != null) return orbisArchive.readAt(buf, off, len, pos, true);
            synchronized (zfile) {
                zfile.seek(pos);
                int N = len;''')
replace('''            synchronized (zfile) {
                zfile.seek(pos);
                return zfile.read(buf, off, len);''','''            if (orbisArchive != null) return orbisArchive.readAt(buf, off, len, pos, false);
            synchronized (zfile) {
                zfile.seek(pos);
                return zfile.read(buf, off, len);''')
replace('long ziplen = zfile.length();','long ziplen = orbisArchive != null ? orbisArchive.length() : zfile.length();')
(source/'ZipFile.java').write_text(t,encoding='utf-8');shutil.copyfile(HERE/'OrbisZipArchive.java',source/'OrbisZipArchive.java')
legal=out/'legal';legal.mkdir();shutil.copyfile(ROOT/'.deps/openjdk17-bsd/LICENSE',legal/'LICENSE');shutil.copyfile(ROOT/'.deps/openjdk17-bsd/ASSEMBLY_EXCEPTION',legal/'ASSEMBLY_EXCEPTION')
commands=[];env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
def run(c,label):
 c=list(map(str,c));p=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);print(label+' passed',flush=True)
jdk=ROOT/'.deps/jdk-17.0.16+8/bin';classes=out/'classes'
run([jdk/'javac.exe','-proc:none','--patch-module','java.base='+str(out/'source'),'-d',classes,*source.glob('*.java')],'compile-pinned-ZipFile-and-bounded-reader')
run([jdk/'javac.exe','-proc:none','-d',out/'test-classes',HERE/'ArchivePoolReference.java'],'compile-archive-fixture')
for mode in ['stock','pool']:
 run([jdk/'java.exe','-Xverify:all','--patch-module','java.base='+str(classes),'--add-opens','java.base/java.util.zip=ALL-UNNAMED','-Dps4java.zipfile.pool.enabled='+str(mode=='pool').lower(),'-cp',out/'test-classes','ArchivePoolReference',out/mode,mode],'actual-ZipFile-'+mode+'-content-concurrency-mutation-delete')
payloads={('runtime/ps4-zipfile-pool-classes/'+p.relative_to(classes).as_posix()):bind(p) for p in classes.rglob('*.class')}
target.write_text(json.dumps(dict(schema=1,status='PC_actual_ZipFile_descriptor_pool_pass_physical_limit_unmeasured',outputDirectory=str(out),upstream=bind(original),source=[bind(p)for p in source.glob('*.java')],changes=changes,fixture=bind(HERE/'ArchivePoolReference.java'),payloads=payloads,commands=commands,maximumRetainedArchiveDescriptors=8,originalZipParsingAndSignatureVerificationUnchanged=True,openDeletePreserved=True,vanillaAndAccountUnpatched=True,physicalPs4Verified=False),indent=2)+'\n');print(target)
