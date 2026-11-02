"""Verify actual bootstrap JSON distinguishes pending calls from real returns."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'native/openjdk/zero_bootstrap_probe.cpp'
text=source.read_text()
body=text[text.index('extern "C" void ps4jvm_zero_bootstrap_json'):]
clang=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
passed=[]
with tempfile.TemporaryDirectory(prefix='zero-report-',dir='D:/PS4-Java-Builds') as temporary:
    directory=Path(temporary); fixture=directory/'report.cpp'; exe=directory/'report.exe'
    fixture.write_text(r'''
#include "zero_bootstrap_probe.h"
#include <stdlib.h>
#define JNI_OK 0
struct Ps4jvmZeroRuntimeReport {
  unsigned stage,vm_phase;
  unsigned long long vm_page_bytes,polling_allocation_bytes,polling_reserved_address;
  int polling_bad_protect_code,polling_good_protect_code;
  int mapping_code,signal_code,jump_code,posix_signals_code,minimum_stack_code,image_map_code,image_unmap_code;
  unsigned long long image_mapped_bytes;
  int canonicalizer_resolve_code,canonicalizer_native_errno,canonicalizer_module_id,canonicalizer_adapter_code;
  unsigned canonicalizer_native_calls,canonicalizer_native_returned,canonicalizer_native_succeeded;
  unsigned long long canonicalizer_backend_address;
};
static int native_case;
void ps4jvm_get_zero_runtime_report(Ps4jvmZeroRuntimeReport* r) {
  *r={};r->stage=10;r->vm_phase=42;
  r->canonicalizer_resolve_code=r->canonicalizer_native_errno=r->canonicalizer_adapter_code=78;r->canonicalizer_module_id=-1;
  if(native_case>=7) {
    r->canonicalizer_resolve_code=0;r->canonicalizer_module_id=99;r->canonicalizer_backend_address=123456;r->canonicalizer_native_calls=1;
    if(native_case!=10) {r->canonicalizer_native_returned=1;r->canonicalizer_adapter_code=78;}
    if(native_case==8) {r->canonicalizer_native_succeeded=1;r->canonicalizer_adapter_code=0;}
    if(native_case==9) {r->canonicalizer_adapter_code=92;}
  }
}
'''+body+r'''
int main(int argc,char** argv) {
  Ps4jvmZeroBootstrapReport r={};r.attempted=1;r.create_code=78;r.destroy_code=78;
  int mode=argc>1?atoi(argv[1]):0;
  if(mode==1){r.create_returned=1;r.create_code=-1;}
  if(mode>=2){r.create_returned=1;r.create_code=0;r.vm_present=r.env_present=1;}
  if(mode>=3){r.destroy_attempted=1;}
  if(mode==4){r.destroy_returned=1;r.destroy_code=0;}
  if(mode==5){r.env_present=0;}
  if(mode==6){r.create_returned=0;}
  native_case=mode;
  if(mode>=7&&mode<=10){r.create_returned=0;r.create_code=78;r.vm_present=r.env_present=0;}
  if(mode>=11) {
    native_case=0;
    r.gc_attempted=r.gc_returned=1;r.gc_code=0;r.gc_result=7;
    r.gc_collection_proven=r.gc_reference_dequeued=r.gc_referent_cleared=r.gc_strong_sentinel_preserved=1;
    r.stress_attempted=r.stress_returned=1;r.stress_code=0;r.stress_result=1108823318528LL;
    r.stress_callback_calls=256;r.stress_callback_thread_mask=15;r.stress_callback_errors=0;r.stress_synchronization_proven=1;
    if(mode==12)r.gc_returned=0;
    if(mode==13)r.gc_result=3;
    if(mode==14)r.gc_strong_sentinel_preserved=0;
    if(mode==15)r.create_returned=0;
    if(mode==16)r.stress_callback_calls=255;
    if(mode==17)r.stress_callback_thread_mask=7;
    if(mode==18)r.stress_callback_errors=1;
    if(mode==19)r.stress_returned=0;
    if(mode==20)r.stress_result++;
    if(mode==21){r.gc_code=92;r.stress_code=92;}
    if(mode==22){r.destroy_returned=1;r.destroy_code=-1;}
    if(mode==23)r.gc_reference_dequeued=0;
    if(mode==24)r.gc_referent_cleared=0;
  }
  if(mode>=25) {
    r.zip_attempted=r.zip_returned=1;r.zip_code=0;r.zip_result=127;
    if(mode==26)r.zip_returned=0;
    if(mode==27)r.zip_result=63;
    if(mode==28)r.zip_code=92;
    if(mode==29)r.create_returned=0;
    if(mode==30)r.zip_attempted=0;
  }
  fputs("{\"probes\":{\"ignored\":null",stdout);
  ps4jvm_zero_bootstrap_json(stdout,&r);puts("}}");
}
''')
    subprocess.run([str(clang),'-std=c++17','-O2','-Wformat','-Werror=format','-I',str(ROOT/'native/openjdk'),str(fixture),'-o',str(exe)],check=True,capture_output=True)
    def result(mode):
        raw=subprocess.run([str(exe),str(mode)],check=True,capture_output=True,text=True).stdout
        return json.loads(raw)['probes']['jvmZeroBootstrap']
    pending=result(0);assert pending['attempted'] and not pending['createReturned'] and pending['createReturnCode'] is None and not pending['jniVmCreated'];passed.append('pending ENOSYS is not a JNI return')
    failed=result(1);assert failed['createReturned'] and failed['createReturnCode']==-1 and not failed['jniVmCreated'];passed.append('actual JNI error is retained')
    created=result(2);assert created['jniVmCreated'] and not created['javaExecuted'];passed.append('created VM is distinct from Java execution')
    destroying=result(3);assert destroying['destroyAttempted'] and not destroying['destroyReturned'] and destroying['destroyCode'] is None;passed.append('pending destroy has no return code')
    destroyed=result(4);assert destroyed['destroyReturned'] and destroyed['destroyCode']==0;passed.append('actual destroy return is retained')
    partial=result(5);assert not partial['jniVmCreated'];passed.append('missing env rejects complete creation')
    unreturned=result(6);assert not unreturned['jniVmCreated'] and unreturned['createReturnCode'] is None;passed.append('unreturned call rejects stale success fields')
    assert pending['runtimeStage']==10 and pending['vmPhase']==42;passed.append('startup phase survives separately from gate')
    assert pending['canonicalizerResolveCode']==78 and pending['canonicalizerAdapterCode']==78 and pending['canonicalizerNativeErrno']==78 and pending['canonicalizerModuleId']==-1 and pending['canonicalizerNativeCalls']==0 and not pending['canonicalizerNativeReturned'] and not pending['canonicalizerNativeSucceeded'] and pending['canonicalizerBackendAddress']==0;passed.append('native canonicalizer remains pending before execution')
    native_failed=result(7);assert native_failed['canonicalizerResolveCode']==0 and native_failed['canonicalizerAdapterCode']==78 and native_failed['canonicalizerNativeErrno']==78 and not native_failed['canonicalizerNativeErrnoAvailable'] and native_failed['canonicalizerNativeReturned'] and not native_failed['canonicalizerNativeSucceeded'];passed.append('native NULL without a verified errno ABI remains unsupported')
    native_ok=result(8);assert native_ok['canonicalizerNativeSucceeded'] and native_ok['canonicalizerNativeReturned'] and native_ok['canonicalizerNativeErrno']==78 and not native_ok['canonicalizerNativeErrnoAvailable'] and native_ok['canonicalizerModuleId']==99 and native_ok['canonicalizerBackendAddress']==123456 and not native_ok['jniVmCreated'] and not native_ok['javaExecuted'];passed.append('native canonicalizer success is not VM or Java success')
    invalid_output=result(9);assert invalid_output['canonicalizerAdapterCode']==92 and invalid_output['canonicalizerNativeReturned'] and not invalid_output['canonicalizerNativeSucceeded'];passed.append('native output validation failure is retained')
    native_pending=result(10);assert native_pending['canonicalizerNativeCalls']==1 and not native_pending['canonicalizerNativeReturned'] and not native_pending['canonicalizerNativeSucceeded'] and native_pending['canonicalizerAdapterCode']==78 and native_pending['canonicalizerNativeErrno']==78;passed.append('in-flight native call has no returned result')
    complete=result(11);assert complete['gcCollectionProven'] and complete['gcReferenceDequeued'] and complete['gcReferentCleared'] and complete['gcStrongSentinelPreserved'] and complete['stressSynchronizationProven'];passed.append('complete observed GC and JNI stress tuples are recorded')
    for mode,label in ((12,'unreturned GC'),(13,'wrong GC result'),(14,'unpreserved strong sentinel'),(23,'no queued reference'),(24,'referent not cleared')):
        incomplete=result(mode)
        assert not incomplete['gcCollectionProven'] and not incomplete['gcReferenceDequeued'] and not incomplete['gcReferentCleared'] and not incomplete['gcStrongSentinelPreserved']
        passed.append(label+' rejects GC proof despite stale true flags')
    no_vm=result(15);assert not no_vm['jniVmCreated'] and not no_vm['gcCollectionProven'] and not no_vm['stressSynchronizationProven'];passed.append('unreturned VM creation rejects all new proofs')
    for mode,label in ((16,'missing callback'),(17,'missing worker'),(18,'callback validation error'),(19,'unreturned stress'),(20,'wrong stress checksum')):
        assert not result(mode)['stressSynchronizationProven']
        passed.append(label+' rejects stress proof despite stale true flags')
    failed_new=result(21);assert not failed_new['gcCollectionProven'] and not failed_new['stressSynchronizationProven'];passed.append('returned stage failures reject both new proofs')
    failed_destroy=result(22);assert failed_destroy['gcCollectionProven'] and failed_destroy['stressSynchronizationProven'] and failed_destroy['destroyReturned'] and failed_destroy['destroyCode']==-1;passed.append('observed stage passes remain distinct from failed VM shutdown')
    assert result(25)['zipCompressionProven'];passed.append('complete exact ZIP proof')
    for mode,label in ((26,'unreturned ZIP'),(27,'partial ZIP mask'),(28,'ZIP exception'),(29,'ZIP without VM'),(30,'ZIP without attempt')):
        assert not result(mode)['zipCompressionProven'];passed.append(label+' rejects stale ZIP proof')
    for mode in (0,11,25):
        assert not result(mode)['javaJarClasspathVerified'] and not result(mode)['javaNioMetadataVerified']
    passed.append('ZIP never promotes JAR classpath or NIO')
report={'schema':1,'status':'passed','cases':passed,'source':str(source),
        'sourceSha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'scope':'Actual formatter with explicit fixture states; no JNI/Java or console execution'}
(ROOT/'artifacts/openjdk-zero-probe-report-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'passed','cases':len(passed)}))
