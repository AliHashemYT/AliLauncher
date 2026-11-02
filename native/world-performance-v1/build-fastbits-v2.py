"""Repack only three Zero members; retain all previously checked VM members."""
from pathlib import Path
from datetime import datetime,timezone
import concurrent.futures,hashlib,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve();data=p.read_bytes();return dict(path=str(p),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def members(p):
 result={};strings=b''
 with open(p,'rb') as f:
  assert f.read(8)==b'!<arch>\n'
  while True:
   header=f.read(60)
   if not header:break
   assert len(header)==60 and header[58:]==b'`\n'
   name=header[:16].decode().strip();size=int(header[48:58]);data=f.read(size)
   if size&1:assert f.read(1)==b'\n'
   if name=='//':strings=data;continue
   if name=='/':continue
   if name.startswith('/'):
    start=int(name[1:]);name=strings[start:strings.index(b'/\n',start)].decode()
   else:name=name.rstrip('/')
   assert name not in result;result[name]=hashlib.sha256(data).hexdigest()
 return result
def main():
 target=ROOT/'artifacts/hotspot-zero-fast-bits-v2.json';assert not target.exists()
 basefile=ROOT/'artifacts/hotspot-world-o3-safe-v3.json';base=json.loads(basefile.read_text());overlay=HERE/'zero-fastbits-v2'
 fixture=ROOT/'artifacts/zero-fast-bits-reference-v2.json';assert fixture.exists()
 out=Path('D:/PS4-Java-Builds/hotspot-zero-fast-bits-v2')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[];env=dict(os.environ);env.pop('_JAVA_OPTIONS',None)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
 def run(c,label,timeout=180):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>24000:
   rsp=out/(label+'.rsp');rsp.write_text('\n'.join(json.dumps(v) for v in c[1:])+'\n',encoding='utf-8');execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,env=env,capture_output=True,text=True,timeout=timeout);p=out/(label+'.log');p.write_text(r.stdout+r.stderr,encoding='utf-8');row=dict(command=c,executionCommand=execution,exitCode=r.returncode,log=bind(p));commands.append(row);assert not r.returncode,p;return r.stdout
 replacements={
  'cpu-zero-zeroInterpreter_zero.o':'cpu/zero/zeroInterpreter_zero.cpp',
  'share-interpreter-abstractInterpreter.o':'share/interpreter/abstractInterpreter.cpp',
  'share-interpreter-zero-zeroInterpreterGenerator.o':'share/interpreter/zero/zeroInterpreterGenerator.cpp'}
 units=[]
 def compile_unit(item):
  member,relative=item;old=next(x for x in base['units'] if x['member']==member);cmd=list(old['command']);original=Path(cmd[cmd.index('-c')+1]);cmd[cmd.index('-c')+1]=str(overlay/relative);cmd[cmd.index('-o')+1]=str(out/member);cmd[1:1]=['-I',str(overlay/'cpu/zero'),'-I',str(original.parent)];run(cmd,'compile-'+member);return dict(member=member,source=bind(overlay/relative),object=bind(out/member),originalCommand=old['command'])
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:units=list(pool.map(compile_unit,replacements.items()))
 oldarchive=Path(base['hotspotArchive']['path']);assert bind(oldarchive)==base['hotspotArchive'];oldhashes=members(oldarchive);assert oldhashes==base['archiveMemberHashes'] and len(oldhashes)==510
 archive=out/'libhotspot-zero-fast-bits.a';shutil.copyfile(oldarchive,archive);run([llvm/'llvm-ar.exe','rcs',archive,*[out/n for n in replacements]],'replace-only-three-zero-members')
 newhashes=members(archive);assert len(newhashes)==510 and set(oldhashes)==set(newhashes);changed=[name for name in oldhashes if oldhashes[name]!=newhashes[name]];assert set(changed)==set(replacements)
 symbols=run([llvm/'llvm-nm.exe','--defined-only',out/'cpu-zero-zeroInterpreter_zero.o'],'target-control-symbols')
 for symbol in ['ps4java_zero_fastbits_set_enabled','ps4java_zero_fastbits_get_enabled']:assert symbol in symbols
 oldlink=next(r['command'] for r in base['commands'] if Path(r['command'][0]).name=='ld.lld.exe');link=list(oldlink);assert str(oldarchive) in link;link[link.index(str(oldarchive))]=str(archive);link[link.index('-o')+1]=str(out/'vm-layout-link-only.elf');run(link,'strict-link-existing-image-and-jni',timeout=240)
 javaRef=json.loads((ROOT/'artifacts/minecraft-world-java-reference-v1.json').read_text());javac=list(next(r['command'] for r in javaRef['commands'] if 'javac' in r['command'][0]));jdk=ROOT/'.deps/jdk-17.0.16+8/bin'
 def java_compile(sources,name):
  classes=out/(name+'-classes');classes.mkdir();command=list(javac);command[command.index('-d')+1]=str(classes);command=command[:-1]+list(map(str,sources));run(command,'compile-target-'+name);jar=out/(name+'.jar');run([jdk/'jar.exe','--create','--file',jar,'-C',classes,'.'],'package-'+name);return jar,classes
 bridgeSources=[HERE/'v2/RealMinecraftStart.java',HERE/'v2/WorldPerformanceObserver.java',HERE/'WorldDiagnosticPolicy.java'];bridgeJar,classes=java_compile(bridgeSources,'ps4-minecraft-world-bridge')
 probeJar,probeClasses=java_compile([overlay/'FloatBitsProbe.java'],'ps4-float-bits-probe')
 result=run([jdk/'java.exe','-Xint','-cp',probeClasses,'org.ps4java.launch.FloatBitsProbe'],'host-actual-probe-new-getters');assert '"checks":96' in result and '"checksum":9516446150656' in result
 report=dict(schema=1,status='target_compiled_510_member_zero_fast_bits_leaf_candidate_and_sparse_world_bridge',outputDirectory=str(out),ancestorBuild=bind(basefile),exactLeafReference=bind(fixture),hotspotArchive=bind(archive),strictLink=bind(out/'vm-layout-link-only.elf'),targetMembers=510,preservedTargetMembers=507,changedTargetMembers=3,changedMembers=changed,archiveMemberHashes=newhashes,units=units,header=bind(overlay/'cpu/zero/zeroInterpreter_zero.hpp'),cApi=['int ps4java_zero_fastbits_set_enabled(int enabled)','int ps4java_zero_fastbits_get_enabled(void)'],probeJar=bind(probeJar),bridgeJar=bind(bridgeJar),bridgeSources=[bind(p) for p in bridgeSources],probeSource=bind(overlay/'FloatBitsProbe.java'),probeRunSignature='()I',probeExpectedChecks=96,probeExpectedChecksum=9516446150656,probeTimingGetters=['lastRawBitRoundtripNs()J','lastDirectBufferPutFloatNs()J','lastChecksum()J','lastChecks()I'],javaImageChanged=False,jniRegistryChanged=False,existingO3InterpreterMemberPreserved=newhashes['share-interpreter-zero-bytecodeInterpreter.o']==oldhashes['share-interpreter-zero-bytecodeInterpreter.o'],imageGateObjectPreserved=True,jitEnabled=False,consoleTested=False,performanceImprovementMeasuredOnPs4=False,scope='Four pure Float/Double raw-bit leaves replace JNI/FFI only when enabled and no safepoint/debug fallback is needed. C control is bootstrap-only before Main, not concurrent. No game JAR, Java image, binding registry or other VM members change. Same-target A/B correctness and timings required before trusting speed.',commands=commands,test=bind(__file__))
 target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),archive=str(archive),bridge=str(bridgeJar),probe=str(probeJar))),flush=True)
if __name__=='__main__':main()
