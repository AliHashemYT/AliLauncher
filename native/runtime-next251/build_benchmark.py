"""AliLauncher by AliHashemYT. Package a separate-process C2 runtime check.

The shared Java17 game runtime remains byte-identical. Genuine upstream JRE
files are pinned; this experiment replaces only its libjvm with our source build.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,shutil,subprocess,zipfile
from build_c2_slice import ROOT,LLVM,bind

def main():
    sdk=ROOT/'.deps/openorbis-0.5.4';jdk=ROOT/'.deps/jdk-17.0.16+8'
    prxPath=ROOT/'artifacts/alilauncher-c2-prx251.json';prx=json.loads(prxPath.read_text());assert prx['status']=='native_C2_Parallel_PRX_built_not_PS4_loaded'
    assert bind(prx['prx']['path'])==prx['prx']
    archive=Path('G:/OrbisCraft-Builds/cyrene-native-runtime-assets/jre17-orbis-x86_64.tar.xz')
    assert bind(archive)['sha256']=='7d3bd37bb76f221b2cd23f78a8124e09ee972720183c8332f0fe1525e68f1952'
    out=Path('G:/OrbisCraft-Builds/c2-benchmark251')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    stage=out/'runtime-c2';stage.mkdir();commands=[]
    import tarfile
    with tarfile.open(archive)as t:t.extractall(stage,filter='data')
    jre=stage/'jdk17';oldJvm=bind(jre/'lib/server/libjvm.prx');shutil.copyfile(prx['prx']['path'],jre/'lib/server/libjvm.prx')
    (stage/'integration-provenance.json').write_text(json.dumps(dict(upstreamArchive=bind(archive),originalUpstreamJvm=oldJvm,replacement=prx['prx'],replacementSource=prxPath.name,sourceBuiltC2=True,physicalPS4Loaded=False),indent=2)+'\n')
    def run(c,label):
        c=list(map(str,c));p=subprocess.run(c,cwd=out,env=dict(os.environ,OO_PS4_TOOLCHAIN=str(sdk)),capture_output=True,text=True,encoding='utf8',errors='replace',timeout=240)
        log=out/(label+'.log');log.write_text(p.stdout+p.stderr,encoding='utf8');commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));print(label,p.returncode,flush=True);assert not p.returncode,str(log);return p.stdout+p.stderr
    classes=out/'classes';source=Path(__file__).with_name('C2Benchmark251.java')
    run([jdk/'bin/javac.exe','--release','17','-d',classes,source],'compile-Java-correctness-workload')
    # Run the exact workload with a real host compiler and Parallel collector.
    host=run([jdk/'bin/java.exe','-Xmx384m','-XX:+UseParallelGC','-XX:ActiveProcessorCount=4','-XX:CICompilerCount=2','-XX:-TieredCompilation','-XX:CompileThreshold=500','-cp',classes,'C2Benchmark251'],'host-workload-C2-Parallel-correctness')
    assert 'C2_251_JAVA_PASS' in host
    jar=stage/'bench.jar';run([jdk/'bin/jar.exe','--create','--file',jar,'-C',classes,'.'],'archive-original-correctness-workload')
    (stage/'ready.ini').write_text('schema=1\nstatus=experimental\nphysicalPS4Loaded=false\ngameRuntimeChanged=false\n')
    files=[dict(target='/app0/runtime-c2/'+p.relative_to(stage).as_posix(),file=bind(p))for p in sorted(stage.rglob('*'))if p.is_file()]
    header='struct C2Input{const char*path;unsigned long long bytes;const char*sha;};\nstatic const C2Input c2_inputs[]={\n'+''.join('{"'+r['target']+'",'+str(r['file']['bytes'])+'ULL,"'+r['file']['sha256']+'"},\n'for r in files)+'};\n'
    (out/'c2_identity.h').write_text(header,encoding='utf8')
    runner=Path(__file__).with_name('c2_runner.cpp');obj=out/'c2-runner.o'
    run([LLVM/'clang++.exe','--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-fno-exceptions','-fno-rtti','-isysroot',sdk,'-isystem',sdk/'include','-nostdinc++','-isystem',sdk/'include/c++/v1','-I',out,'-I',ROOT/'native/minecraft-entry-probe-v2','-I',ROOT/'native/openjdk','-I',ROOT/'.deps/openjdk17-bsd/src/java.base/share/native/include','-I',ROOT/'.deps/openjdk17-bsd/src/java.base/unix/native/include','-c',runner,'-o',obj],'compile-real-Orbis-fresh-process-driver')
    elf=out/'c2bench.elf';run([LLVM/'ld.lld.exe','-m','elf_x86_64','-pie','--script',sdk/'link.x','--eh-frame-hdr','--no-undefined','-o',elf,sdk/'lib/crt1.o',obj,'-L'+str(sdk/'lib'),'--start-group','-lc++','-lc++abi','-lc','-lm','-lclang_rt.builtins-x86_64','--end-group','-lkernel','-lSceSystemService','-lSceSysmodule'],'strict-native-driver-link')
    baseline=json.loads(Path('G:/OrbisCraft-Builds/dev234/package-001/package.json').read_text());auth=baseline['commands'][0]['command'][-1]
    oelf=out/'c2bench.oelf';binary=out/'c2bench.bin';run([sdk/'bin/windows/create-fself.exe','-in',elf,'-out',oelf,'--eboot',binary,'--paid','0x3800000000000011','--authinfo',auth],'convert-native-benchmark-SELF')
    receipt=ROOT/'artifacts/alilauncher-c2-benchmark251.json'
    receipt.write_text(json.dumps(dict(schema=1,status='native_C2_validation_candidate_built_not_PS4_executed',outputDirectory=str(out),runtimeDirectory=str(stage),executable=bind(elf),binary=bind(binary),runtimeFiles=files,sourceBuiltVm=bind(prxPath),commands=commands,sources=[bind(p)for p in [Path(__file__),runner,source,out/'c2_identity.h']],hostWorkloadPassed=True,physicalPS4Tested=False,worldsOpened=False,gameRuntimeChanged=False),indent=2)+'\n',encoding='utf8');print(receipt)
if __name__=='__main__':main()
