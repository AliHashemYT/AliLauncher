/* AliLauncher — created and maintained by AliHashemYT.
 * Bounded observation around the genuine upstream verifier. Return all four
 * upstream outcomes unchanged: verified, VerifyError, OOM, ClassFormatError. */
#include "verifier_bridge.h"
#include <atomic>
namespace {
std::atomic<unsigned> calls{0},failures{0};
using InferenceVerifier=jboolean (*)(JNIEnv*,jclass,char*,jint,jint);
static_assert(__is_same(decltype(&VerifyClassForMajorVersion),InferenceVerifier),"OpenJDK25 verifier ABI differs");
static_assert(__is_same(decltype(&ali237_verify),InferenceVerifier),"Orbis verifier bridge ABI differs");
}
extern "C" jboolean ali237_verify(JNIEnv* env,jclass klass,char* message,jint length,jint major){
    const unsigned index=calls.fetch_add(1,std::memory_order_relaxed);
    if(index==0)ali237_verifier_marker(1,major);
    const jboolean result=VerifyClassForMajorVersion(env,klass,message,length,major);
    unsigned failure=0;if(result!=1)failure=failures.fetch_add(1,std::memory_order_relaxed)+1;
    if(index==0||(failure&&failure<=8))ali237_verifier_marker(2,result);
    return result;
}
extern "C" void ali237_verifier_counts(unsigned* count,unsigned* failed){
    if(count)*count=calls.load(std::memory_order_relaxed);
    if(failed)*failed=failures.load(std::memory_order_relaxed);
}
