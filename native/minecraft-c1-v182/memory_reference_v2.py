from pathlib import Path
from datetime import datetime,timezone
import json,os,subprocess,re
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8'
def main():
 target=ROOT/'artifacts/heap2048-reference-1.82-v2.json';assert not target.exists();out=Path('D:/PS4-Java-Builds/heap2048-reference-1.82')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 def run(c,label,expected=0,cwd=None,timeout=180):
  c=list(map(str,c));p=subprocess.run(c,env=env,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout);log=out/(label+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,expectedExitCode=expected,log=bind(log)));assert p.returncode==expected,str(log);print(label+' passed',flush=True);return p.stdout+p.stderr
 exe=out/'heap.exe';run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE,HERE/'direct_heap.cpp',HERE/'direct_reference.cpp','-o',exe],'compile-real-heap-adapter')
 for case in ['happy','two-gib','hint-reject','allocate-failure','map-failure','protect-failure','bad-offset','overflow-offset','misaligned-map','overlap','map-and-free-failure','protect-and-unmap-failure','unmap-failure','free-failure','reset-failure']:run([exe,case],'real-pages-'+case)
 header=out/'kernel_reference_api.h';header.write_text('#pragma once\n#include <stddef.h>\n#include <stdint.h>\nextern "C" size_t sceKernelGetDirectMemorySize(void);\n')
 exe=out/'census.exe';run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-DMEMORY_CENSUS_REFERENCE=1','-I',out,'-I',HERE,HERE/'census_reference.cpp','-o',exe],'compile-actual-kernel-census')
 assert 'CENSUS_REFERENCE_PASS'in run([exe],'kernel-ledger-and-free-spans',cwd=out)
 census=json.loads((out/'census.json').read_text())['physicalMemoryCensus'];assert census['gpuAccessiblePhysicalMappedBytes']==census['scanoutPhysicalMappedBytes']==8*1024*1024 and census['directFreeBytesAcrossSpans']==48*1024*1024 and census['complete']
 source=(HERE/'budget.cpp').read_text();part=source[source.index('extern "C" int ps4java_select_heap'):source.index('extern "C" void ps4java_budget_json')];admission=out/'actual-admission.cpp';admission.write_text('#include "runtime.h"\n#include "orbis_pool_probe.h"\n#include <errno.h>\nstatic unsigned heap;static int heap_gate;\n'+part)
 exe=out/'admission.exe';run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',HERE,'-I',ROOT/'native/openjdk',admission,HERE/'admission_reference.cpp','-o',exe],'compile-actual-admission-body');run([exe],'exact-heap-or-failure-no-downgrade')
 classes=out/'classes';run([JDK/'bin/javac.exe','-d',classes,HERE/'HeapExperiment.java'],'compile-high-water-java-probe')
 good=run([JDK/'bin/java.exe','-Xms1024m','-Xmx2048m','-XX:+UseSerialGC','-XX:TieredStopAtLevel=1','-XX:CICompilerCount=1','-Dps4java.heap.probeMiB=1664','-cp',classes,'org.ps4java.launch.HeapExperiment'],'real-Windows-Java-1664MiB-live-set')
 assert '"stage":"passed"'in good and '"liveArrayBytesVerified":1744830464'in good
 bad=run([JDK/'bin/java.exe','-Xms1024m','-Xmx1536m','-XX:+UseSerialGC','-Dps4java.heap.probeMiB=1664','-cp',classes,'org.ps4java.launch.HeapExperiment'],'smaller-Java-heap-cannot-pass-probe',1);assert 'did not receive sufficient actual JVM capacity'in bad
 result=dict(schema=1,status='actual_new_direct_core_2064MiB_pages_kernel_ledger_admission_and_1664MiB_Java_live_set_PC_passed',outputDirectory=str(out),commands=commands,sources=[bind(HERE/x)for x in ['direct_heap.cpp','direct_heap.h','orbis_heap.cpp','budget.cpp','memory_census.cpp','direct_reference.cpp','census_reference.cpp','HeapExperiment.java',Path(__file__).name]],physicalPs42GiBProven=False,actualPS4GraphicsFootprintMeasured=False,coreMaximumTestedBytes=2064*1024*1024,javaLiveSetVerifiedBytes=1664*1024*1024,onlyCpuRWJavaHeap=True,gpuCapImplemented=False,scope='Real Windows pages and Java plus injected public kernel failures/fragmentation. Physical PS4 correctness, full graphics attribution and gameplay headroom require console data.')
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
