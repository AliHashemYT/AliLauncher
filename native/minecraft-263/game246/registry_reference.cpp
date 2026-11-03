/* AliLauncher â€” created and maintained by AliHashemYT.
 * Host-only validation. Sentinel function addresses are never invoked.
 * The production registry source is compiled unchanged as a separate unit.
 */
#include "orbis_builtin_java.h"
#include "jni_util.h"
#include "verifier_bridge.h"
#include "expected_tables.h"
#include <stdio.h>
#include <errno.h>
#include <string.h>
#include <vector>
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"REGISTRY246_FAILED line=%d\n",__LINE__);return 2;}}while(0)
static void sentinel(){}
extern "C" jstring JNICALL JNU_NewStringPlatform(JNIEnv*,const char*){return nullptr;}
extern "C" const char* GetStringPlatformChars(JNIEnv*,jstring,jboolean*){return nullptr;}
extern "C" jboolean ali237_verify(JNIEnv*,jclass,char*,jint,jint){return JNI_FALSE;}
extern "C" void* ali238_find_opengl_jni(const char*){return nullptr;}
static std::vector<Ps4jvmBuiltinSymbol> table(const char*const*names,size_t count){std::vector<Ps4jvmBuiltinSymbol> out;for(size_t i=0;i<count;i++)out.push_back({names[i],sentinel});return out;}
int main(int argc,char**argv){
    CHECK(argc==2);bool baseline=!strcmp(argv[1],"baseline244");CHECK(baseline||!strcmp(argv[1],"corrected246"));
    auto old=table(names245,sizeof(names245)/sizeof(names245[0]));
    CHECK(ps4jvm_register_builtin_java(old.data(),old.size())==EINVAL);
    CHECK(ps4jvm_builtin_java_handle()==nullptr);
    Ps4jvmBuiltinSymbol bad={nullptr,sentinel};CHECK(ps4jvm_register_builtin_java(&bad,1)==EINVAL);
    bad={"Java_Fixture",nullptr};CHECK(ps4jvm_register_builtin_java(&bad,1)==EINVAL);
    bad={"JNI_OnLoad_unknown",sentinel};CHECK(ps4jvm_register_builtin_java(&bad,1)==EINVAL);
    bad={"Java_Fixture",sentinel};CHECK(ps4jvm_register_builtin_java(&bad,1)==ENOENT);
    CHECK(ps4jvm_register_builtin_java(nullptr,1)==EINVAL);CHECK(ps4jvm_register_builtin_java(&bad,0)==EINVAL);CHECK(ps4jvm_register_builtin_java(&bad,4097)==EINVAL);
    Ps4jvmBuiltinSymbol duplicate[]={{"Java_Fixture",sentinel},{"Java_Fixture",sentinel}};CHECK(ps4jvm_register_builtin_java(duplicate,2)==EINVAL);
    Ps4jvmBuiltinSymbol unsorted[]={{"Java_Z",sentinel},{"Java_A",sentinel}};CHECK(ps4jvm_register_builtin_java(unsorted,2)==EINVAL);
    char longName[513];memset(longName,'x',512);longName[512]=0;bad={longName,sentinel};CHECK(ps4jvm_register_builtin_java(&bad,1)==EINVAL);
    auto good=baseline?table(names244,sizeof(names244)/sizeof(names244[0])):table(names246,sizeof(names246)/sizeof(names246[0]));
    CHECK(ps4jvm_register_builtin_java(good.data(),good.size())==0);
    void* handle=ps4jvm_builtin_java_handle();CHECK(handle!=nullptr);
    for(const auto& entry:good){void* p=nullptr;CHECK(ps4jvm_builtin_java_lookup(handle,entry.name,&p)==0);CHECK(p==reinterpret_cast<void*>(sentinel));}
    CHECK(ps4jvm_register_builtin_java(good.data(),good.size())==0);
    auto copied=good;CHECK(ps4jvm_register_builtin_java(copied.data(),copied.size())==EBUSY);
    void*p=reinterpret_cast<void*>(1);CHECK(ps4jvm_builtin_java_lookup(handle,"JNI_OnLoad_dynamic_net",&p)==ENOENT);CHECK(p==nullptr);
    p=reinterpret_cast<void*>(1);CHECK(ps4jvm_builtin_java_lookup(nullptr,"Java_Fixture",&p)==EINVAL);CHECK(p==nullptr);CHECK(ps4jvm_builtin_java_lookup(handle,"Java_Fixture",nullptr)==EINVAL);
    printf("REGISTRY246_REFERENCE_PASSED checks=%u tableEntries=%zu internalHelperRejected=true strictValidationPreserved=true callableBodiesInjectedNotInvoked=true\n",checks,good.size());return 0;
}
