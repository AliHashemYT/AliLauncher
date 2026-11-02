"""Exercise the production platform-properties cache without unsafe SDK structs."""
from pathlib import Path
import hashlib
import json
import subprocess

root = Path(__file__).resolve().parents[2]
out = root / 'build/libjava-properties/reference'
out.mkdir(parents=True,exist_ok=True)
upstream = root / '.deps/openjdk17-bsd'
source = root / 'native/libjava/orbis_properties.c'
header = source.with_suffix('.h')
fixture = out / 'reference.c'
fixture.write_text(r'''
#include "orbis_properties.h"
#include "orbis_io.h"
#include "java_props.h"
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static unsigned checks=0, queries=0, cwds=0, stats=0, throws=0, string_calls=0;
static int cwd_mode=0, release_mode=0, stat_mode=0;
static const char* actual_cwd="/data/ps4java/profile";
#define CHECK(v) do {++checks; if(!(v)){printf("FAIL line %d\n",__LINE__);return 1;}}while(0)
char* getcwd(char* output,size_t bytes) {
    ++cwds;
    if(cwd_mode==1){errno=ENOENT;return NULL;}
    if(cwd_mode==2){memset(output,'x',bytes);return output;}
    if(cwd_mode==3){((uint64_t*)(output+bytes))[0]=0;return output;}
    if(cwd_mode==4){strcpy(output,"relative");return output;}
    strcpy(output,actual_cwd);return output;
}
int sysctlbyname(const char* name,void* output,size_t* bytes,const void* next,size_t next_bytes) {
    ++queries;
    if(strcmp(name,"kern.osrelease") || next || next_bytes){errno=EINVAL;return -1;}
    if(release_mode==1){errno=ENOENT;return -1;}
    if(release_mode==2){*bytes=129;return 0;}
    if(release_mode==3){((uint64_t*)(output+*bytes))[0]=0;return 0;}
    if(release_mode==4){memset(output,'x',*bytes);return 0;}
    if(release_mode==5){strcpy(output,"");*bytes=1;return 0;}
    if(release_mode==6){strcpy(output,"\xf0\x9f\x8e\xae");*bytes=5;return 0;}
    strcpy(output,"9.00");*bytes=5;return 0;
}
int ps4jvm_io_stat(const char* path,Ps4jvmIoStat* output) {
    ++stats; memset(output,0,sizeof(*output));
    if(stat_mode==1){errno=ENOENT;return -1;}
    output->st_mode=stat_mode==2?0100000:0040000;
    return 0;
}
void JNU_ThrowByName(JNIEnv* env,const char* type,const char* message) {
    (void)env;(void)type;(void)message;++throws;
}
jstring JNU_NewStringPlatform(JNIEnv* env,const char* text) {
    (void)env;++string_calls;return (jstring)(uintptr_t)text;
}
int main() {
    Ps4jvmPropertiesReport report;
    Ps4jvmPropertiesConfig config={"/data/ps4java","/data/ps4java/tmp",NULL,NULL,NULL,NULL};
    CHECK(ps4jvm_get_properties_report(NULL)==EINVAL);
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.schema==1 && !report.configured && !report.frozen);
    CHECK(ps4jvm_configure_properties(NULL)==EINVAL);
    CHECK(GetJavaProperties(NULL)==NULL && !throws);
    CHECK(GetJavaProperties((JNIEnv*)1)==NULL && throws==1);
    CHECK(ps4jvm_configure_properties(&config)==0);
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.configured && !report.frozen && report.canaries_intact);
    CHECK(!strcmp(report.observed_working_directory,actual_cwd) && !strcmp(report.observed_kernel_release,"9.00"));
    CHECK(!report.user_dir_configured && !report.user_name_configured && !report.locale_configured);
    config.home_directory="relative";CHECK(ps4jvm_configure_properties(&config)==EINVAL);
    config.home_directory="/data/../escape";CHECK(ps4jvm_configure_properties(&config)==EINVAL);
    config.home_directory="/data//wrong";CHECK(ps4jvm_configure_properties(&config)==EINVAL);
    config.home_directory="/data/ps4java/";CHECK(ps4jvm_configure_properties(&config)==EINVAL);
    char long_path[1025];memset(long_path,'a',sizeof(long_path));long_path[0]='/';long_path[1024]=0;
    config.home_directory=long_path;CHECK(ps4jvm_configure_properties(&config)==ENAMETOOLONG);
    config.home_directory="/data/ps4java";
    config.user_name="\xed\xa0\x80";CHECK(ps4jvm_configure_properties(&config)==EILSEQ);
    config.user_name="line\nbreak";CHECK(ps4jvm_configure_properties(&config)==EILSEQ);
    config.user_name="";CHECK(ps4jvm_configure_properties(&config)==EINVAL);
    config.user_name=NULL;config.language="en_US";CHECK(ps4jvm_configure_properties(&config)==EINVAL);
    config.language="e";CHECK(ps4jvm_configure_properties(&config)==EINVAL);
    config.language="en";config.country="us";CHECK(ps4jvm_configure_properties(&config)==EINVAL);
    config.country="1234";CHECK(ps4jvm_configure_properties(&config)==ENAMETOOLONG);
    config.country=NULL;stat_mode=1;CHECK(ps4jvm_configure_properties(&config)==ENOENT);
    stat_mode=2;CHECK(ps4jvm_configure_properties(&config)==ENOTDIR);stat_mode=0;
    cwd_mode=1;CHECK(ps4jvm_configure_properties(&config)==ENOENT);
    config.working_directory="/data/ps4java/profile";CHECK(ps4jvm_configure_properties(&config)==0);
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.cwd_code==ENOENT && report.user_dir_configured);
    config.working_directory=NULL;cwd_mode=2;CHECK(ps4jvm_configure_properties(&config)==ENAMETOOLONG);
    cwd_mode=3;CHECK(ps4jvm_configure_properties(&config)==EFAULT);
    cwd_mode=4;CHECK(ps4jvm_configure_properties(&config)==EINVAL);cwd_mode=0;
    release_mode=1;CHECK(ps4jvm_configure_properties(&config)==0);
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.release_code==ENOENT && !report.kernel_release_available);
    release_mode=2;CHECK(ps4jvm_configure_properties(&config)==0);
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.release_code==EPROTO);
    release_mode=3;CHECK(ps4jvm_configure_properties(&config)==EFAULT);
    release_mode=4;CHECK(ps4jvm_configure_properties(&config)==0);
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.release_code==EPROTO);
    release_mode=5;CHECK(ps4jvm_configure_properties(&config)==0);
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.release_code==ERANGE);
    release_mode=6;CHECK(ps4jvm_configure_properties(&config)==0);
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.release_code==EILSEQ);
    release_mode=1;config.working_directory="/data/ps4java/profile";
    config.user_name="PS4 \xf0\x9f\x8e\xae";config.language="it";config.country="IT";
    CHECK(ps4jvm_configure_properties(&config)==0);
    java_props_t* props=GetJavaProperties(NULL);
    CHECK(props!=NULL && !strcmp(props->os_name,"Orbis") && !strcmp(props->os_arch,"amd64") && !strcmp(props->os_version,"unknown"));
    CHECK(!strcmp(props->user_home,"/data/ps4java") && !strcmp(props->user_dir,"/data/ps4java/profile") && !strcmp(props->tmp_dir,"/data/ps4java/tmp"));
    CHECK(!strcmp(props->user_name,config.user_name) && !strcmp(props->format_language,"it") && !strcmp(props->display_country,"IT"));
    CHECK(!strcmp(props->encoding,"UTF-8") && !strcmp(props->sun_jnu_encoding,"UTF-8") && !strcmp(props->unicode_encoding,"UnicodeLittle"));
    CHECK(!strcmp(props->cpu_endian,"little") && !strcmp(props->data_model,"64") && !props->patch_level && !props->cpu_isalist);
    CHECK(!strcmp(props->file_separator,"/") && !strcmp(props->path_separator,":") && !strcmp(props->line_separator,"\n"));
    CHECK(!props->format_script && !props->display_script && !props->format_variant && !props->display_variant);
#ifdef JDK_ARCH_ABI_PROP_NAME
    CHECK(!strcmp(props->sun_arch_abi,JDK_ARCH_ABI_PROP_NAME));
#endif
#ifdef _BSDONLY_SOURCE
    CHECK(!strcmp(props->java_net_preferIPv4Stack,"true"));
#endif
    const unsigned before_queries=queries,before_cwds=cwds,before_stats=stats;
    CHECK(GetJavaProperties(NULL)==props && queries==before_queries && cwds==before_cwds && stats==before_stats);
    CHECK(ps4jvm_configure_properties(&config)==EPERM && !strcmp(props->user_name,config.user_name));
    CHECK(ps4jvm_get_properties_report(&report)==0 && report.frozen && report.configured && report.user_name_configured && report.locale_configured);
    CHECK(GetStringPlatform(NULL,props->user_name)==(jstring)(uintptr_t)props->user_name && string_calls==1);
    printf("PASS: %u production Orbis property-cache validation checks\n",checks);
}
''')
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
includes = [source.parent] + [upstream/p for p in ('src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava',
    'src/java.base/share/native/include','src/java.base/unix/native/include',
    'src/hotspot/share/include','src/hotspot/os/posix/include')]
exe = out / 'reference.exe'
command = [str(llvm/'clang.exe'),'-std=c11','-O2','-static','-UWIN32']
for directory in includes: command += ['-I',str(directory)]
command += [str(source),str(fixture),'-o',str(exe)]
compiled = subprocess.run(command,capture_output=True,text=True)
(out/'compile.log').write_text(compiled.stdout+compiled.stderr)
if compiled.returncode: raise SystemExit('Properties reference compilation failed: '+str(out/'compile.log'))
result = subprocess.run([str(exe)],check=True,capture_output=True,text=True)
variants = []
variant_exe = out/'reference-optional-fields.exe'
variant_command = command[:1]+['-D_BSDONLY_SOURCE=1','-DJDK_ARCH_ABI_PROP_NAME="sysv"']+command[1:]
variant_command[variant_command.index('-o')+1] = str(variant_exe)
subprocess.run(variant_command,check=True,capture_output=True,text=True)
variant_result = subprocess.run([str(variant_exe)],check=True,capture_output=True,text=True)
variants.append({'defines':['_BSDONLY_SOURCE=1','JDK_ARCH_ABI_PROP_NAME="sysv"'],
    'command':variant_command,'output':variant_result.stdout.strip()})
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = {'schema':1,'status':'passed','source':str(source),'sourceSha256':sha(source),
    'header':str(header),'headerSha256':sha(header),'command':command,'output':result.stdout.strip(),'variants':variants,
    'consoleTested':False,'javaExecuted':False,
    'scope':'Production properties/config cache against real pinned java_props_t with injected bounded OS outputs and directory metadata'}
(root/'artifacts/libjava-properties-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(result.stdout.strip())
print(variant_result.stdout.strip())
