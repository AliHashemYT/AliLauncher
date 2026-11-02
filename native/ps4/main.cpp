#define _GNU_SOURCE 1
#include <orbis/libkernel.h>
#include <orbis/VideoOut.h>
#include <orbis/Pad.h>
#include <orbis/UserService.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <time.h>
#include "runtime_host.h"
#include "usb_diagnostics.h"
#include "application_exit.h"
#include "platform_services.h"
#if defined(PS4JAVA_MESA_PROBE) && !defined(PS4JAVA_RUNTIME_DEPENDENCIES)
#error "Mesa diagnostic must include the runtime dependency checks"
#endif
#if defined(PS4JAVA_LWJGL_CORE) && !defined(PS4JAVA_MESA_PROBE)
#error "LWJGL core diagnostic must include Mesa and synchronization checks"
#endif
#ifdef PS4JAVA_MESA_PROBE
#include "../mesa/probe.h"
#include "../openjdk/orbis_sync_probe.h"
#ifdef PS4JAVA_LWJGL_CORE
#include "../lwjgl/core_probe.h"
#ifdef PS4JAVA_JVM_FOUNDATION
#include "../jimage/console_probe.h"
#include "../openjdk/orbis_memory.h"
#ifdef PS4JAVA_JVM_OS_PROBE
#include "../openjdk/orbis_pool_probe.h"
#include "../openjdk/orbis_signal_probe.h"
#ifdef PS4JAVA_JVM_CONTEXT_PROBE
#ifdef PS4JAVA_JVM_MODULE_PROBE
#ifdef PS4JAVA_JVM_PROTECTION_PROBE
#include "../openjdk/protection_context_probe.h"
#else
#include "../openjdk/module_context_probe.h"
#endif
#define PS4JAVA_APP_VERSION "1.13"
#ifdef PS4JAVA_LIBJAVA_IO_PROBE
#undef PS4JAVA_APP_VERSION
#ifdef PS4JAVA_JVM_PROTECTION_PROBE
#define PS4JAVA_APP_VERSION "1.15"
#else
#define PS4JAVA_APP_VERSION "1.14"
#endif
#include "../libjava/console_probe.h"
#include "../openjdk/address_audit.h"
#endif
#else
#include "../openjdk/context_probe.h"
#define PS4JAVA_APP_VERSION "1.12"
#endif
#else
#define PS4JAVA_APP_VERSION "1.11"
#endif
#else
#define PS4JAVA_APP_VERSION "1.10"
#endif
#else
#define PS4JAVA_APP_VERSION "1.09"
#endif
#else
#define PS4JAVA_APP_VERSION "1.08"
#endif
#endif
#ifdef PS4JAVA_RUNTIME_DEPENDENCIES
#include "../libffi/ffi_probe.h"
#include "../zlib/zlib_probe.h"
#include "../openjdk/fdlibm_probe.h"
#ifndef PS4JAVA_APP_VERSION
#define PS4JAVA_APP_VERSION "1.07"
#endif
#else
#define PS4JAVA_APP_VERSION "1.06"
#endif
#ifdef PS4JAVA_JVM_IDENTITY_PROBE
#include "../openjdk/module_bridge_probe.h"
#undef PS4JAVA_APP_VERSION
#define PS4JAVA_APP_VERSION "1.16"
#endif
#ifdef PS4JAVA_FILE_METADATA_PROBE
#include "../libjava/metadata_probe.h"
#undef PS4JAVA_APP_VERSION
#define PS4JAVA_APP_VERSION "1.17"
#endif
#ifdef PS4JAVA_JNI_BOOTSTRAP_PROBE
#include "../openjdk/jni_bootstrap_probe.h"
#undef PS4JAVA_APP_VERSION
#define PS4JAVA_APP_VERSION "1.18"
#endif
#ifdef PS4JAVA_EMBEDDED_PREFLIGHT
#include "../openjdk/embedded_preflight_probe.h"
#undef PS4JAVA_APP_VERSION
#define PS4JAVA_APP_VERSION "1.19"
#endif
#ifdef PS4JAVA_ZERO_BOOTSTRAP
#include "../openjdk/zero_bootstrap_probe.h"
#undef PS4JAVA_APP_VERSION
#define PS4JAVA_APP_VERSION "1.28"
#endif
#ifdef PS4JAVA_NIO_METADATA_PROBE
#include "../libnio/console_probe.h"
#undef PS4JAVA_APP_VERSION
#define PS4JAVA_APP_VERSION "1.29"
#endif

namespace {
#ifdef PS4JAVA_NIO_METADATA_PROBE
Ps4NioMetadataReport nioMetadataReport{};
int nioMetadataCode=ENOSYS;
#endif
#ifdef PS4JAVA_ZERO_BOOTSTRAP
Ps4jvmZeroBootstrapReport zeroReport{};
int zeroCode=-1;
#endif
#ifdef PS4JAVA_EMBEDDED_PREFLIGHT
Ps4jvmEmbeddedPreflight embeddedReport{};
int embeddedCode=-1;
#endif
#ifdef PS4JAVA_JNI_BOOTSTRAP_PROBE
Ps4jvmBootstrapReport bootstrapReport{};
int bootstrapCode = -1;
#endif
#ifdef PS4JAVA_FILE_METADATA_PROBE
Ps4jvmMetadataReport metadataReport{};
int metadataCode = -1;
#endif
constexpr int width = 1280, height = 720;
constexpr size_t frameBytes = width * height * sizeof(uint32_t);
constexpr size_t mapBytes = (2 * frameBytes + 0x1fffff) & ~size_t(0x1fffff);
const char* root = "/data/ps4java";
FILE* logfile = nullptr;
FILE* usbLogfile = nullptr;
DiagnosticUsb usb;
int exportCode = 0;
ApplicationExit applicationExit;
PlatformServices services;
constexpr int notRun = INT32_MIN;
char runId[96] = {};
// BEGIN_PS4JAVA_RUN_HISTORY
FILE* historyLogfile = nullptr;
char historyDirectory[256] = {};
int historyCode = 0;
bool writeReportFile(const char* destination);
void log(const char* label, int code);
void historyFailure(int code) {
    if(historyCode==0) historyCode=code?code:EIO;
}
int historyPath(char* output,size_t bytes,const char* name) {
    const int length=snprintf(output,bytes,"%s/%s",historyDirectory,name);
    return length<0 || static_cast<size_t>(length)>=bytes?ENAMETOOLONG:0;
}
int openHistoryLog(const char* mode) {
    if(!historyDirectory[0]) return historyCode?historyCode:ENOENT;
    char path[288];int code=historyPath(path,sizeof(path),"diagnostic.log");
    if(!code) {historyLogfile=fopen(path,mode);if(!historyLogfile)code=errno?errno:EIO;}
    if(code)historyFailure(code);
    return code;
}
int initializeRunHistory() {
    char parent[256];
    const int length=snprintf(parent,sizeof(parent),"%s/runs",root);
    if(length<0 || static_cast<size_t>(length)>=sizeof(parent)) {historyFailure(ENAMETOOLONG);return historyCode;}
    if(mkdir(parent,0777)!=0 && errno!=EEXIST) {historyFailure(errno);return historyCode;}
    for(unsigned collision=0;collision<16;++collision) {
        char candidate[256];
        const int size=collision?snprintf(candidate,sizeof(candidate),"%s/%s-%s-%u",parent,PS4JAVA_APP_VERSION,runId,collision):
                                 snprintf(candidate,sizeof(candidate),"%s/%s-%s",parent,PS4JAVA_APP_VERSION,runId);
        if(size<0 || static_cast<size_t>(size)>=sizeof(candidate)) {historyFailure(ENAMETOOLONG);return historyCode;}
        if(mkdir(candidate,0777)==0) {
            memcpy(historyDirectory,candidate,static_cast<size_t>(size)+1);
            return openHistoryLog("w");
        }
        if(errno!=EEXIST) {historyFailure(errno);return historyCode;}
    }
    historyFailure(EEXIST);return historyCode;
}
void appendHistory(const char* label,int code,bool isStage) {
    if(!historyLogfile)return;
    const int count=isStage?fprintf(historyLogfile,"stage=%s\n",label):fprintf(historyLogfile,"%s: %d\n",label,code);
    if(count<0 || fflush(historyLogfile)!=0)historyFailure(errno);
}
int flushHistoryLog() {
    if(!historyLogfile)return historyCode;
    if(fflush(historyLogfile)!=0 || sceKernelFsync(fileno(historyLogfile))!=0)historyFailure(errno);
    return historyCode;
}
void closeHistoryLog() {
    if(!historyLogfile)return;
    flushHistoryLog();
    if(fclose(historyLogfile)!=0)historyFailure(errno);
    historyLogfile=nullptr;
}
int checkpointRunHistory() {
    if(!historyDirectory[0])return historyCode;
    flushHistoryLog();
    char temporary[288],destination[288];
    int code=historyPath(temporary,sizeof(temporary),"capabilities.json.tmp");
    if(!code)code=historyPath(destination,sizeof(destination),"capabilities.json");
    if(!code) {
        errno=0;
        if(!writeReportFile(temporary))code=errno?errno:EIO;
        else if(rename(temporary,destination)!=0)code=errno?errno:EIO;
    }
    if(code)historyFailure(code);
    return historyCode;
}
bool writeReport(const char* destination) {
    const int history=checkpointRunHistory();
    const bool latest=writeReportFile(destination);
    if(history)log("run history checkpoint failed",history);
    return latest;
}
// END_PS4JAVA_RUN_HISTORY
#ifdef PS4JAVA_JVM_IDENTITY_PROBE
Ps4jvmModuleBridgeReport moduleBridgeReport{};
int moduleBridgeCode=notRun;
#endif
struct Results { int display=notRun, pad=notRun, storage=notRun, heap=notRun, threads=notRun, clock=notRun, network=notRun, execMap=notRun; } results;
#ifdef PS4JAVA_RUNTIME_DEPENDENCIES
int ffiCode=notRun, zlibCode=notRun, mathCode=notRun;
Ps4jFfiProbeReport ffiReport{};
#endif
#ifdef PS4JAVA_MESA_PROBE
constexpr int mesaWidth=640, mesaHeight=360;
unsigned char* mesaPixels=nullptr;
Ps4JavaMesaProbe mesaReport{};
int mesaCode=notRun;
int mesaImageCode=notRun;
uint64_t mesaProbeMicros=0;
int jvmSyncCode=notRun;
Ps4jvmSyncProbeReport jvmSyncReport{};
#endif
#ifdef PS4JAVA_LWJGL_CORE
int lwjglCoreCode=notRun;
Ps4jLwjglReport lwjglCoreReport{};
#endif
#ifdef PS4JAVA_JVM_FOUNDATION
int jimageCode=notRun, memoryQueryCode=notRun;
Ps4jvmImageReport imageReport{};
Ps4jvmMemoryReport memoryReport{};
#endif
#ifdef PS4JAVA_JVM_OS_PROBE
int poolCode=notRun, signalCode=notRun;
Ps4jvmPoolReport poolReport{};
Ps4jvmSignalReport signalReport{};
#ifdef PS4JAVA_JVM_CONTEXT_PROBE
Ps4jvmContextReport contextReport{};
#ifdef PS4JAVA_LIBJAVA_IO_PROBE
Ps4jvmIoReport ioReport{};
int ioCode=notRun;
Ps4jvmAddressAudit addressAudit{};
#endif
#endif
#endif
void log(const char* label, int code) {
    printf("%s: %d\n", label, code);
    if (logfile) { fprintf(logfile, "%s: %d\n", label, code); fflush(logfile); }
    if (usbLogfile) { fprintf(usbLogfile, "%s: %d\n", label, code); fflush(usbLogfile); }
    appendHistory(label,code,false);
}
void stage(const char* name) {
    if (logfile) { fprintf(logfile, "stage=%s\n", name); fflush(logfile); }
    if (usbLogfile) { fprintf(usbLogfile, "stage=%s\n", name); fflush(usbLogfile); }
    appendHistory(name,0,true);
}
void logUsb() {
    log("filesystem sandbox",usb.sandbox);
    for(int i=0;i<DiagnosticUsb::count;++i) {
        char label[80], mount[32]; DiagnosticUsb::mountPath(mount,sizeof(mount),i);
        snprintf(label,sizeof(label),"%s mount stat",mount); log(label,usb.mountCodes[i]);
        snprintf(label,sizeof(label),"%s native marker",mount); log(label,usb.markerCodes[i]);
        snprintf(label,sizeof(label),"%s libc marker errno",mount); log(label,usb.stdioCodes[i]);
        snprintf(label,sizeof(label),"%s %s",mount,usb.phases[i]); log(label,usb.codes[i]);
    }
}
// Small local bitmap alphabet, five columns by seven rows.
const unsigned char glyphs[36][7] = {
 {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},{30,1,1,14,1,1,30},
 {2,6,10,18,31,2,2},{31,16,16,30,1,1,30},{14,16,16,30,17,17,14},{31,1,2,4,8,8,8},
 {14,17,17,14,17,17,14},{14,17,17,15,1,1,14},{14,17,17,31,17,17,17},{30,17,17,30,17,17,30},
 {14,17,16,16,16,17,14},{30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
 {14,17,16,23,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},{7,2,2,2,2,18,12},
 {17,18,20,24,20,18,17},{16,16,16,16,16,16,31},{17,27,21,21,17,17,17},{17,25,21,19,17,17,17},
 {14,17,17,17,17,17,14},{30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
 {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},{17,17,17,17,17,10,4},
 {17,17,17,21,21,21,10},{17,17,10,4,10,17,17},{17,17,10,4,4,4,4},{31,1,2,4,8,16,31}
};
void rect(uint32_t* pixels, int x, int y, int w, int h, uint32_t color) {
    for(int row=y;row<y+h && row<height;++row) for(int col=x;col<x+w && col<width;++col)
        if(row>=0 && col>=0) pixels[row*width+col] = color;
}
void text(uint32_t* pixels, int x, int y, const char* line, uint32_t color=0xffe8eef8, int scale=3) {
    for(;*line;++line,x+=6*scale) {
        char c=*line; if(c>='a' && c<='z') c-=32;
        int index = c>='0' && c<='9' ? c-'0' : c>='A' && c<='Z' ? c-'A'+10 : -1;
        if(index>=0) {
            for(int row=0;row<7;++row) for(int col=0;col<5;++col)
                if(glyphs[index][row] & (1<<(4-col))) rect(pixels,x+col*scale,y+row*scale,scale,scale,color);
        }
        else if(c=='-') rect(pixels,x,y+3*scale,5*scale,scale,color);
        else if(c=='.') rect(pixels,x+2*scale,y+6*scale,scale,scale,color);
        else if(c=='/') { for(int i=0;i<5;++i) rect(pixels,x+(4-i)*scale,y+(i+1)*scale,scale,scale,color); }
        else if(c==':') { rect(pixels,x+2*scale,y+2*scale,scale,scale,color); rect(pixels,x+2*scale,y+5*scale,scale,scale,color); }
    }
}
void jsonString(FILE* file,const char* value) {
    fputc('"',file);
    for(const unsigned char* p=reinterpret_cast<const unsigned char*>(value);*p;++p) {
        if(*p=='"' || *p=='\\') {fputc('\\',file);fputc(*p,file);}
        else if(*p<32) fprintf(file,"\\u%04x",*p);
        else fputc(*p,file);
    }
    fputc('"',file);
}
bool writeReportFile(const char* destination) {
    FILE* file=fopen(destination,"w"); if(!file) return false;
#ifdef PS4JAVA_EMULATOR_SMOKE
    const char* evidence="emulator-only";
#else
    const char* evidence="console-diagnostic";
#endif
    fprintf(file,"{\"schema\":2,\"appVersion\":\"%s\",\"runId\":\"%s\",\"target\":\"ps4\",\"firmwareTarget\":\"11.00\",\"evidence\":\"%s\",\"runHistory\":{\"code\":%d,\"logOpen\":%s,\"directory\":",PS4JAVA_APP_VERSION,runId,evidence,historyCode,historyLogfile?"true":"false");
    jsonString(file,historyDirectory);fprintf(file,"},\"serviceModules\":{\"videoout\":%d,\"user\":%d,\"pad\":%d},\"probes\":{",services.video,services.user,services.pad);
    const char* names[]={"display","pad","storage","heap","threads","clock","networkLoopback","executableMapping"};
    int codes[]={results.display,results.pad,results.storage,results.heap,results.threads,results.clock,results.network,results.execMap};
    for(int i=0;i<8;++i) fprintf(file,"%s\"%s\":{\"status\":\"%s\",\"code\":%d}",i?",":"",names[i],codes[i]==notRun?"not_run":codes[i]==0?"passed":codes[i]==ENOSYS?"unavailable":"failed",codes[i]);
#ifdef PS4JAVA_RUNTIME_DEPENDENCIES
    const char* dependencyNames[]={"libffiCalls","zlibCompression","openjdkMath"};
    const int dependencyCodes[]={ffiCode,zlibCode,mathCode};
    for(int i=0;i<3;++i) fprintf(file,",\"%s\":{\"status\":\"%s\",\"code\":%d}",dependencyNames[i],dependencyCodes[i]==notRun?"not_run":dependencyCodes[i]==0?"passed":"failed",dependencyCodes[i]);
    fprintf(file,",\"libffiDetails\":{\"version\":\"3.4.8\",\"completedCases\":%u,\"failedCases\":%u,\"caseCodes\":[",ffiReport.passed,ffiReport.failed);
    for(unsigned i=0;i<ffiReport.case_count;++i) fprintf(file,"%s%d",i?",":"",ffiReport.case_codes[i]);
    fprintf(file,"],\"closures\":\"unavailable\"}");
#endif
#if defined(PS4JAVA_ZERO_BOOTSTRAP)
    fprintf(file,",\"java17\":{\"status\":\"unavailable\",\"reason\":\"Embedded Zero candidate under test; complete Java compatibility not established\"}");
#else
    fprintf(file,",\"java17\":{\"status\":\"unavailable\",\"reason\":\"No PS4 libjvm port installed\"}");
#endif
#ifdef PS4JAVA_MESA_PROBE
    fprintf(file,",\"jvmSynchronization\":{\"status\":\"%s\",\"code\":%d,\"completedCases\":%u,\"failedCases\":%u,\"canariesIntact\":%s,\"nativeHandleBytes\":%zu,\"sdkMutexattrBytes\":%zu,\"sdkCondattrBytes\":%zu,\"observedStackBytes\":%zu,\"defaultConditionClock\":%d,\"workerLockCode\":%d,\"workerSignalCode\":%d,\"workerUnlockCode\":%d,\"timedwaitCode\":%d,\"joinCode\":%d,\"caseCodes\":[",
        jvmSyncCode==notRun?"not_run":jvmSyncCode==0?"passed":"failed",jvmSyncCode,jvmSyncReport.completed_cases,jvmSyncReport.failed_cases,jvmSyncReport.canaries_intact?"true":"false",
        jvmSyncReport.native_handle_storage_bytes,jvmSyncReport.sdk_mutexattr_bytes,jvmSyncReport.sdk_condattr_bytes,jvmSyncReport.observed_stack_bytes,jvmSyncReport.native_cond_clock,
        jvmSyncReport.worker_lock_code,jvmSyncReport.worker_signal_code,jvmSyncReport.worker_unlock_code,jvmSyncReport.timedwait_code,jvmSyncReport.join_code);
    for(unsigned i=0;i<PS4JVM_SYNC_CASES;++i)fprintf(file,"%s%d",i?",":"",jvmSyncReport.case_codes[i]);
    fprintf(file,"]}");
    fprintf(file,",\"openGL32\":{\"status\":\"%s\",\"code\":%d,\"backend\":\"Mesa 25.0.7 OSMesa softpipe\",\"width\":640,\"height\":360,\"contextCreated\":%s,\"major\":%d,\"minor\":%d,\"shader\":%s,\"texture\":%s,\"depth\":%s,\"framebuffer\":%s,\"blit\":%s,\"glError\":%u,\"probeMicros\":%llu,\"version\":",
        mesaCode==notRun?"not_run":mesaCode==0?"passed":"failed",mesaCode,mesaReport.context_created?"true":"false",mesaReport.version_major,mesaReport.version_minor,
        mesaReport.shader_compiled?"true":"false",mesaReport.texture_verified?"true":"false",mesaReport.depth_verified?"true":"false",mesaReport.framebuffer_complete?"true":"false",mesaReport.blit_verified?"true":"false",mesaReport.gl_error,(unsigned long long)mesaProbeMicros);
    jsonString(file,mesaReport.version);fprintf(file,",\"imageWriteCode\":%d,\"renderer\":",mesaImageCode);jsonString(file,mesaReport.renderer);
    fprintf(file,",\"detail\":");jsonString(file,mesaReport.detail);fprintf(file,"}");
#else
    fprintf(file,",\"openGL32\":{\"status\":\"unavailable\",\"reason\":\"No PS4 OSMesa port installed\"}");
#endif
#ifdef PS4JAVA_LWJGL_CORE
    fprintf(file,",\"lwjglCore\":{\"status\":\"%s\",\"code\":%d,\"sourceVersion\":\"3.3.1\",\"completedCases\":%d,\"pointerBytes\":%d,\"jniVmTested\":%s,\"callbacksTested\":%s,\"detail\":",
        lwjglCoreCode==notRun?"not_run":lwjglCoreCode==0?"passed":"failed",lwjglCoreCode,lwjglCoreReport.completed_cases,lwjglCoreReport.pointer_bytes,
        lwjglCoreReport.jni_vm_tested?"true":"false",lwjglCoreReport.callbacks_tested?"true":"false");
    jsonString(file,lwjglCoreReport.detail?lwjglCoreReport.detail:"");fprintf(file,"}");
#endif
#ifdef PS4JAVA_JVM_FOUNDATION
    fprintf(file,",\"jimageReader\":{\"status\":\"%s\",\"code\":%d,\"completedCases\":%u,\"statCode\":%d,\"imageCode\":%d,\"missingCode\":%d,\"imageBytes\":%lld,\"resourceBytes\":%lld,\"readBytes\":%lld,\"bytesMatch\":%s,\"javaExecuted\":false,\"fixtureOrbisRuntimeCompatible\":false}",
        jimageCode==notRun?"not_run":jimageCode==0?"passed":"failed",jimageCode,imageReport.completed_cases,
        imageReport.stat_code,imageReport.image_code,imageReport.missing_code,(long long)imageReport.image_bytes,
        (long long)imageReport.resource_bytes,(long long)imageReport.read_bytes,imageReport.bytes_match?"true":"false");
    fprintf(file,",\"jvmMemoryQueries\":{\"status\":\"%s\",\"code\":%d,\"physicalCode\":%d,\"freeCode\":%d,\"cacheCode\":%d,\"inactiveCode\":%d,\"physicalBytes\":%llu,\"availableBytes\":%llu,\"pageBytes\":%llu,\"physicalWidth\":%u,\"canariesIntact\":%s,\"javaExecuted\":false}",
        memoryQueryCode==notRun?"not_run":memoryQueryCode==0?"passed":!memoryReport.canaries_intact?"failed":"unavailable",memoryQueryCode,
        memoryReport.physical_code,memoryReport.free_code,memoryReport.cache_code,memoryReport.inactive_code,
        (unsigned long long)memoryReport.physical_bytes,(unsigned long long)memoryReport.available_bytes,
        (unsigned long long)memoryReport.page_bytes,memoryReport.physical_width,memoryReport.canaries_intact?"true":"false");
#endif
#ifdef PS4JAVA_JVM_OS_PROBE
    fprintf(file,",\"jvmNativePools\":{\"status\":\"%s\",\"code\":%d,\"directCode\":%d,\"flexibleCode\":%d,\"canariesIntact\":%s,\"directCapacityBytes\":%llu,\"directLargestBytes\":%llu,\"flexibleAvailableBytes\":%llu,\"physicalRamMeasured\":false,\"javaExecuted\":false}",
        poolCode==notRun?"not_run":poolCode==0?"passed":"failed",poolCode,poolReport.direct_code,poolReport.flexible_code,poolReport.canaries_intact?"true":"false",
        (unsigned long long)poolReport.direct_capacity,(unsigned long long)poolReport.direct_largest_bytes,(unsigned long long)poolReport.flexible_available);
    fprintf(file,",\"jvmSelfSignal\":{\"status\":\"%s\",\"code\":%d,\"queryCode\":%d,\"maskCode\":%d,\"installCode\":%d,\"sendCode\":%d,\"restoreCode\":%d,\"canariesIntact\":%s,\"delivered\":%u,\"infoSignal\":%u,\"contextPresent\":%s,\"contextLayoutMatches\":%s,\"contextLength\":%llu,\"handlerRetained\":%s,\"javaExecuted\":false}",
        signalCode==notRun?"not_run":signalCode==0?"passed":signalCode==ENOSYS||signalCode==EBUSY?"unavailable":"failed",signalCode,
        signalReport.query_code,signalReport.mask_code,signalReport.install_code,signalReport.send_code,signalReport.restore_code,
        signalReport.canaries_intact?"true":"false",signalReport.delivered,signalReport.info_signal,signalReport.context_present?"true":"false",
        signalReport.context_layout_matches?"true":"false",(unsigned long long)signalReport.context_length,signalReport.handler_retained?"true":"false");
#ifdef PS4JAVA_JVM_CONTEXT_PROBE
    const int contextCode=
#ifdef PS4JAVA_JVM_PROTECTION_PROBE
        contextReport.context_code;
#else
        signalCode;
#endif
    fprintf(file,",\"jvmSignalContext\":{\"status\":\"%s\",\"contextBaseBytes\":%u,\"selectorsMatch\":%s,\"mappingCode\":%d,\"mappingCanariesIntact\":%s,\"pcExecutableMapping\":%s,\"scope\":\"Read-only register prefix and stack/mapping anchors; no fault recovery\",\"javaExecuted\":false}",
        contextCode==notRun?"not_run":contextCode==0?"passed":contextCode==ENOSYS||contextCode==EBUSY?"unavailable":"failed",
        contextReport.context_base_bytes,contextReport.selectors_match?"true":"false",contextReport.mapping_code,
        contextReport.mapping_canaries_intact?"true":"false",contextReport.pc_executable_mapping?"true":"false");
#ifdef PS4JAVA_JVM_MODULE_PROBE
    const int moduleCode=
#ifdef PS4JAVA_JVM_PROTECTION_PROBE
        contextReport.module_validation_code;
#else
        signalCode;
#endif
    fprintf(file,",\"jvmModuleAddress\":{\"status\":\"%s\",\"listCode\":%d,\"infoCode\":%d,\"moduleCount\":%u,\"canariesIntact\":%s,\"controlExecutable\":%s,\"pcExecutable\":%s,\"savedPc\":%llu,\"segmentStart\":%llu,\"segmentEnd\":%llu,\"segmentProtection\":%d,\"javaExecuted\":false}",
        moduleCode==notRun?"not_run":moduleCode==ENOSYS?"unavailable":moduleCode==0?"passed":"failed",
        contextReport.module_list_code,contextReport.module_info_code,contextReport.module_count,
        contextReport.module_canaries_intact?"true":"false",contextReport.control_executable_module?"true":"false",
        contextReport.pc_executable_module?"true":"false",(unsigned long long)signalReport.saved_pc,
        (unsigned long long)contextReport.pc_segment_start,(unsigned long long)contextReport.pc_segment_end,
        contextReport.pc_segment_protection);
#ifdef PS4JAVA_LIBJAVA_IO_PROBE
#ifdef PS4JAVA_JVM_PROTECTION_PROBE
    fprintf(file,",\"jvmExecutableAddresses\":{\"status\":\"%s\",\"code\":%d,\"pcCode\":%d,\"controlCode\":%d,\"pcExecutable\":%s,\"controlExecutable\":%s,\"canariesIntact\":%s,\"pc\":%llu,\"pcStart\":%llu,\"pcEnd\":%llu,\"pcProtection\":%d,\"control\":%llu,\"controlStart\":%llu,\"controlEnd\":%llu,\"controlProtection\":%d,\"javaExecuted\":false}",
        contextReport.address_code==0?"passed":"failed",contextReport.address_code,contextReport.mapping_code,contextReport.control_mapping_code,
        contextReport.pc_executable_mapping?"true":"false",contextReport.control_executable_mapping?"true":"false",
        contextReport.mapping_canaries_intact && contextReport.control_canaries_intact?"true":"false",(unsigned long long)signalReport.saved_pc,
        (unsigned long long)contextReport.mapping_start,(unsigned long long)contextReport.mapping_end,contextReport.mapping_protection,
        (unsigned long long)(uintptr_t)&ps4jvm_context_probe,(unsigned long long)contextReport.control_start,(unsigned long long)contextReport.control_end,contextReport.control_protection);
    fprintf(file,",\"jvmSignalRestoration\":{\"status\":\"%s\",\"code\":%d,\"handlerRetained\":%s,\"javaExecuted\":false}",
        contextReport.restoration_code==0?"passed":"failed",contextReport.restoration_code,signalReport.handler_retained?"true":"false");
    fprintf(file,",\"jvmModuleValidation\":{\"code\":%d,\"reason\":\"%s\",\"handle\":%u,\"returnedSize\":%llu,\"expectedSize\":352,\"javaExecuted\":false}",
        contextReport.module_validation_code,contextReport.module_failure_reason?contextReport.module_failure_reason:"not_run",
        contextReport.module_failure_handle,(unsigned long long)contextReport.module_returned_size);
#endif
#ifdef PS4JAVA_FILE_METADATA_PROBE
    fprintf(file,",\"libjavaFileMetadata\":{\"status\":\"%s\",\"code\":%d,\"completedCases\":%u,\"caseCodes\":[%d,%d,%d,%d,%d,%d],\"cleanupCode\":%d,\"fileMode\":%u,\"directoryMode\":%u,\"lengthBytes\":%lld,\"accessSeconds\":%lld,\"accessNanos\":%lld,\"modifiedSeconds\":%lld,\"modifiedNanos\":%lld,\"missingErrno\":%d,\"compareForward\":%d,\"compareReverse\":%d,\"jniExecuted\":false,\"javaExecuted\":false}",
        metadataCode==0?"passed":"failed",metadataCode,metadataReport.completed_cases,
        metadataReport.case_codes[0],metadataReport.case_codes[1],metadataReport.case_codes[2],metadataReport.case_codes[3],metadataReport.case_codes[4],metadataReport.case_codes[5],
        metadataReport.cleanup_code,metadataReport.file_mode,metadataReport.directory_mode,
        (long long)metadataReport.length_bytes,(long long)metadataReport.access_seconds,(long long)metadataReport.access_nanos,
        (long long)metadataReport.modified_seconds,(long long)metadataReport.modified_nanos,
        metadataReport.missing_errno,metadataReport.forward,metadataReport.reverse);
#endif
    fprintf(file,",\"libjavaFileIo\":{\"status\":\"%s\",\"code\":%d,\"completedCases\":%u,\"bytesMatch\":%s,\"lengthBytes\":%lld,\"availableBytes\":%lld,\"pendingCode\":%d,\"pendingBytes\":%d,\"cleanupCode\":%d,\"jniExecuted\":false,\"javaExecuted\":false}",
        ioCode==notRun?"not_run":ioCode==0?"passed":"failed",ioCode,ioReport.completed_cases,ioReport.bytes_match?"true":"false",
        (long long)ioReport.length_bytes,(long long)ioReport.available_bytes,ioReport.pending_code,ioReport.pending_bytes,ioReport.cleanup_code);
    fprintf(file,",\"jvmAddressAudit\":{\"listCode\":%d,\"count\":%u,\"completed\":%u,\"canariesIntact\":%s,\"javaExecuted\":false,\"ranges\":[",
        addressAudit.list_code,addressAudit.count,addressAudit.completed,addressAudit.canaries_intact?"true":"false");
    const Ps4jvmAddressRange ranges[]={addressAudit.pc,addressAudit.control};
    for(unsigned i=0;i<2;++i) fprintf(file,"%s{\"kind\":\"%s\",\"code\":%d,\"start\":%llu,\"end\":%llu,\"protection\":%d,\"canariesIntact\":%s,\"containsAddress\":%s}",
        i?",":"",i?"control":"pc",ranges[i].code,(unsigned long long)ranges[i].start,(unsigned long long)ranges[i].end,
        ranges[i].protection,ranges[i].canaries_intact?"true":"false",ranges[i].contains_address?"true":"false");
    fprintf(file,"],\"modules\":[");
    for(unsigned i=0;i<addressAudit.completed && i<256;++i) {
        const auto& module=addressAudit.modules[i];
        fprintf(file,"%s{\"handle\":%u,\"code\":%d,\"segmentCount\":%u,\"canariesIntact\":%s,\"outputChanged\":%s,\"segments\":[",
            i?",":"",module.handle,module.code,module.segment_count,module.canaries_intact?"true":"false",module.output_changed?"true":"false");
        for(unsigned n=0;n<4;++n) fprintf(file,"%s{\"start\":%llu,\"size\":%u,\"protection\":%d}",n?",":"",
            (unsigned long long)module.starts[n],module.sizes[n],module.protections[n]);
        fprintf(file,"]}");
    }
    fprintf(file,"]}");
#endif
#endif
#endif
#endif
#ifdef PS4JAVA_JVM_IDENTITY_PROBE
    fprintf(file,",\"jvmProductionModuleBridge\":{\"status\":\"%s\",\"code\":%d,\"requestedCases\":%u,\"completedCases\":%u,\"javaExecuted\":false,\"cases\":[",
        moduleBridgeCode==notRun?"not_run":moduleBridgeCode==0?"passed":"failed",moduleBridgeCode,
        moduleBridgeReport.requested,moduleBridgeReport.completed);
    const char* bridgeKinds[]={"application_code","application_data","saved_pc"};
    for(unsigned i=0;i<3;++i) {
        const auto& item=moduleBridgeReport.cases[i];
        fprintf(file,"%s{\"kind\":\"%s\",\"code\":%d,\"module\":%d,\"address\":%llu,\"base\":%llu}",
            i?",":"",bridgeKinds[i],item.code,item.module,(unsigned long long)item.address,(unsigned long long)item.base);
    }
    fprintf(file,"]}");
#endif
#ifdef PS4JAVA_JNI_BOOTSTRAP_PROBE
    fprintf(file,",\"jvmBootstrap\":{\"status\":\"%s\",\"code\":%d,\"attempted\":%s,\"createReturnCode\":%d,\"locateCode\":%d,\"moduleCode\":%d,\"pathsCode\":%d,\"vmPresent\":%s,\"envPresent\":%s,\"startupPhase\":%d,\"memoryCode\":%d,\"runtimeImageCode\":%d,\"jniVmCreated\":false,\"javaExecuted\":false}",
        !bootstrapReport.attempted?"not_run":bootstrapCode==0?"blocked":"failed",bootstrapCode,
        bootstrapReport.attempted?"true":"false",bootstrapReport.return_code,
        bootstrapReport.locate_code,bootstrapReport.module_code,bootstrapReport.paths_code,
        bootstrapReport.vm_present?"true":"false",bootstrapReport.env_present?"true":"false",
        bootstrapReport.startup_phase,bootstrapReport.memory_code,bootstrapReport.runtime_image_code);
#endif
#ifdef PS4JAVA_EMBEDDED_PREFLIGHT
    ps4jvm_embedded_preflight_json(file,&embeddedReport);
#endif
#ifdef PS4JAVA_ZERO_BOOTSTRAP
    ps4jvm_zero_bootstrap_json(file,&zeroReport);
#endif
#ifdef PS4JAVA_NIO_METADATA_PROBE
    char nioJson[2048];
    if(!ps4jvm_nio_metadata_format(&nioMetadataReport,nioMetadataCode,nioJson,sizeof(nioJson)))
        fprintf(file,",\"nioNativeMetadata\":%s",nioJson);
    else fprintf(file,",\"nioNativeMetadata\":{\"status\":\"failed\",\"serializationFailed\":true,\"javaNioMetadataVerified\":false}");
#endif
    fprintf(file,",\"lwjgl\":{\"status\":\"unavailable\"}},\"nativePlay\":false}\n");
    bool ok = !ferror(file); if(fflush(file)!=0)ok=false; if(sceKernelFsync(fileno(file))!=0) ok=false; if(fclose(file)!=0) ok=false; return ok;
}
#ifdef PS4JAVA_MESA_PROBE
void mesaStage(const char* name) {stage(name);writeReport("/data/ps4java/capabilities.json");}
#ifdef PS4JAVA_LWJGL_CORE
void lwjglStage(const char* name,void*) {stage(name);writeReport("/data/ps4java/capabilities.json");}
#endif
int saveMesaImage() {
    FILE* file=fopen("/data/ps4java/mesa-probe.ppm","wb");if(!file)return errno;
    bool ok=fprintf(file,"P6\n640 360\n255\n")>0;
    for(int y=0;ok && y<mesaHeight;++y) for(int x=0;x<mesaWidth;++x)
        if(fwrite(mesaPixels+4*(y*mesaWidth+x),1,3,file)!=3) {ok=false;break;}
    if(fflush(file)!=0 || sceKernelFsync(fileno(file))!=0)ok=false;
    if(fclose(file)!=0)ok=false;return ok?0:EIO;
}
#endif
int storageProbe() {
    if(mkdir(root,0777)!=0 && errno!=EEXIST) return errno;
    const char* path="/data/ps4java/storage-probe.bin";
    FILE* file=fopen(path,"wb"); if(!file) return errno;
    const unsigned char bytes[]={0,17,127,255};
    bool ok=fwrite(bytes,1,sizeof(bytes),file)==sizeof(bytes); if(fclose(file)!=0) ok=false;
    if(!ok) return EIO;
    file=fopen(path,"rb"); if(!file) return errno;
    unsigned char recovered[sizeof(bytes)]{};
    ok=fread(recovered,1,sizeof(recovered),file)==sizeof(recovered) && memcmp(bytes,recovered,sizeof(bytes))==0;
    fclose(file); unlink(path); return ok?0:EIO;
}
int heapProbe() {
    constexpr size_t bytes=32*1024*1024;
    auto* memory=static_cast<unsigned char*>(malloc(bytes)); if(!memory) return ENOMEM;
    for(size_t i=0;i<bytes;i+=4096) memory[i]=static_cast<unsigned char>((i/4096)%251);
    bool ok=true; for(size_t i=0;i<bytes;i+=4096) if(memory[i]!=static_cast<unsigned char>((i/4096)%251)) ok=false;
    free(memory); return ok?0:EIO;
}
void* threadWork(void* input) { *static_cast<int*>(input)=17; return nullptr; }
int threadProbe() {
    int value=0; pthread_t thread{}; int code=pthread_create(&thread,nullptr,threadWork,&value);
    if(code!=0) return code; code=pthread_join(thread,nullptr); return code?code:value==17?0:EIO;
}
int clockProbe() {
    uint64_t a=0,b=0,wall=0; int code=ps4j_monotonic_nanos(&a); if(code)return code;
    code=sceKernelUsleep(20000); if(code)return code;
    code=ps4j_monotonic_nanos(&b); if(code)return code;
    code=ps4j_wall_millis(&wall); if(code)return code;
    char samples[160]; snprintf(samples,sizeof(samples),"clock samples before=%llu after=%llu wall_ms=%llu",(unsigned long long)a,(unsigned long long)b,(unsigned long long)wall);
    stage(samples);
    return b>a && wall>0?0:EIO;
}
int executableMappingProbe() {
#ifdef PS4JAVA_EMULATOR_SMOKE
    // shadPS4's Windows backend aborts changing this mapping to RX.
    // Keep it unavailable here; the user's PS4 passed this permission probe.
    stage("emulator executable mapping unavailable: Windows protection abort");
    return ENOSYS;
#else
    // Mapping permission test only. No generated code is executed and no kernel state is altered.
    const size_t size=ps4j_page_size(); void* p=ps4j_reserve(size);
    if(!p)return errno;
    int code=ps4j_protect(p,size,1,1,0);
    if(!code) {memset(p,0,size);code=ps4j_protect(p,size,1,0,1);}
    int released=ps4j_release(p,size);return code?code:released;
#endif
}
int networkProbe() {
#ifdef PS4JAVA_EMULATOR_SMOKE
    // shadPS4 0.19.0 stubs getsockname and then aborts in its network error
    // mapper. Hardware already passed this probe. Preserve an unavailable
    // result while exercising the later UI/export/exit paths in smoke builds.
    stage("emulator loopback unavailable: getsockname stub aborts networking");
    return ENOSYS;
#else
    int server=-1,client=-1,peer=-1,code=0;
    server=socket(AF_INET,SOCK_STREAM,0); if(server<0) return errno;
    sockaddr_in address{}; address.sin_len=sizeof(address); address.sin_family=AF_INET;
    address.sin_addr.s_addr=htonl(INADDR_LOOPBACK); address.sin_port=0;
    socklen_t size=sizeof(address); timeval timeout{2,0};
    if(bind(server,reinterpret_cast<sockaddr*>(&address),sizeof(address))!=0 || listen(server,1)!=0 ||
       getsockname(server,reinterpret_cast<sockaddr*>(&address),&size)!=0) code=errno;
    if(!code) { client=socket(AF_INET,SOCK_STREAM,0); if(client<0) code=errno; }
    if(!code) {
        setsockopt(client,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout));
        setsockopt(client,SOL_SOCKET,SO_SNDTIMEO,&timeout,sizeof(timeout));
        if(connect(client,reinterpret_cast<sockaddr*>(&address),sizeof(address))!=0) code=errno;
    }
    if(!code) { peer=accept(server,nullptr,nullptr); if(peer<0) code=errno; }
    if(!code) {
        setsockopt(peer,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout));
        char sent='J',readback=0;
        if(send(client,&sent,1,0)!=1 || recv(peer,&readback,1,0)!=1 || sent!=readback) code=EIO;
    }
    if(peer>=0) close(peer); if(client>=0) close(client); close(server); return code;
#endif
}
class Display {
public:
    int handle=-1; void* memory=nullptr; off_t offset=0; OrbisKernelEqueue queue{};
    uint32_t* frames[2]{}; int current=0; bool allocated=false;
    int open() {
        stage("call sceVideoOutOpen");
        handle=sceVideoOutOpen(ORBIS_VIDEO_USER_MAIN,ORBIS_VIDEO_OUT_BUS_MAIN,0,nullptr);
        log("sceVideoOutOpen",handle);
        if(handle<0) return handle;
        stage("call sceKernelAllocateDirectMemory");
        int code=sceKernelAllocateDirectMemory(0,sceKernelGetDirectMemorySize(),mapBytes,0x200000,3,&offset);
        log("sceKernelAllocateDirectMemory",code);
        if(code<0) return code; allocated=true;
        stage("call sceKernelMapDirectMemory");
        code=sceKernelMapDirectMemory(&memory,mapBytes,0x33,0,offset,0x200000); log("sceKernelMapDirectMemory",code); if(code<0) return code;
        frames[0]=static_cast<uint32_t*>(memory); frames[1]=frames[0]+width*height;
        OrbisVideoOutBufferAttribute attr{};
        stage("call sceVideoOutSetBufferAttribute");
        sceVideoOutSetBufferAttribute(&attr,0x80000000,1,0,width,height,width);
        stage("call sceVideoOutRegisterBuffers");
        code=sceVideoOutRegisterBuffers(handle,0,reinterpret_cast<void**>(frames),2,&attr); log("sceVideoOutRegisterBuffers",code); if(code<0) return code;
        stage("call sceKernelCreateEqueue");
        code=sceKernelCreateEqueue(&queue,"PS4 Java diagnostic flip"); log("sceKernelCreateEqueue",code); if(code<0) return code;
        stage("call sceVideoOutAddFlipEvent");
        code=sceVideoOutAddFlipEvent(queue,handle,nullptr); log("sceVideoOutAddFlipEvent",code); if(code<0) return code;
        stage("call sceVideoOutSetFlipRate");
        code=sceVideoOutSetFlipRate(handle,0); log("sceVideoOutSetFlipRate",code); return code;
    }
    int present(int64_t id) {
        int code=sceVideoOutSubmitFlip(handle,current,ORBIS_VIDEO_OUT_FLIP_VSYNC,id); if(code<0) return code;
        // Finite waits keep a failed display driver from trapping the application indefinitely.
        for(int attempt=0;attempt<120;++attempt) {
            OrbisVideoOutFlipStatus status{};
            code=sceVideoOutGetFlipStatus(handle,&status); if(code<0) return code;
            if(status.flipArg==id) { current=1-current; return 0; }
            OrbisKernelEvent event{}; int count=0; OrbisKernelUseconds wait=100000;
            sceKernelWaitEqueue(queue,&event,1,&count,&wait);
        }
        return ETIMEDOUT;
    }
    ~Display() {
        if(handle>=0) sceVideoOutClose(handle);
        if(queue) sceKernelDeleteEqueue(queue);
        if(memory) sceKernelMunmap(memory,mapBytes);
        if(allocated) sceKernelReleaseDirectMemory(offset,mapBytes);
    }
};
void row(uint32_t* pixels,int y,const char* label,int result) {
    text(pixels,70,y,label);
    text(pixels,790,y,result==0?"PASS":"FAIL",result==0?0xff56dfaf:0xffffad66);
    char code[32]{}; snprintf(code,sizeof(code),"%d",result); text(pixels,955,y,code,0xffa8b7ce,2);
}
bool exportUsb() {
    // Export is user initiated and restricted to this app's diagnostic files.
    const char* names[]={"diagnostic.log","capabilities.json"
#ifdef PS4JAVA_MESA_PROBE
        ,"mesa-probe.ppm"
#endif
    };
    exportCode=0;
    const bool found=usb.discover(); logUsb();
    if(!found) { exportCode=-1; return false; }
    for(const char* name:names) {
#ifdef PS4JAVA_MESA_PROBE
        if(strcmp(name,"mesa-probe.ppm")==0 && mesaImageCode!=0)continue;
#endif
        char from[128],to[160]; snprintf(from,sizeof(from),"%s/%s",root,name); usb.path(to,sizeof(to),name);
        FILE* input=fopen(from,"rb"); if(!input) {exportCode=errno; return false;}
        FILE* output=fopen(to,"wb"); if(!output) { exportCode=errno; fclose(input); return false; }
        char buffer[4096]; size_t n; bool ok=true;
        while((n=fread(buffer,1,sizeof(buffer),input))>0) if(fwrite(buffer,1,n,output)!=n) {ok=false;break;}
        if(ferror(input)) ok=false; fclose(input);
        if(fflush(output)!=0 || sceKernelFsync(fileno(output))!=0) ok=false;
        if(fclose(output)!=0) ok=false;
        if(!ok) {exportCode=errno?errno:EIO; return false;}
    }
    return true;
}
}

int main() {
    setvbuf(stdout,nullptr,_IONBF,0);
    mkdir("/data/ps4java",0777);
    uint64_t wall=0; ps4j_wall_millis(&wall);
    snprintf(runId,sizeof(runId),"%llu-%d-%llu",(unsigned long long)wall,static_cast<int>(getpid()),(unsigned long long)sceKernelGetProcessTime());
    initializeRunHistory();
    logfile=fopen("/data/ps4java/diagnostic.log","w");
    stage("main-entry diagnostic " PS4JAVA_APP_VERSION);
    char runStage[128]; snprintf(runStage,sizeof(runStage),"run-id=%s",runId); stage(runStage);
    if(historyCode)log("run history initialization failed",historyCode);
    // Replace the previous run's report before any optional probes or services.
    if(!writeReport("/data/ps4java/capabilities.json")) log("initial report write failed",errno);
    // Separate automatic startup trace remains readable if the app cannot
    // reach the dashboard or the explicit Square export action.
    if(usb.discover()) {char path[160]; usb.path(path,sizeof(path),"diagnostic-startup.log"); usbLogfile=fopen(path,"w");}
#ifdef PS4JAVA_EMULATOR_SMOKE
    stage("emulator-only automatic export and exit enabled");
#endif
    logUsb();
    applicationExit.initialize(); log("system service module",applicationExit.moduleCode);
    stage("load platform services"); services.initialize(log);
    writeReport("/data/ps4java/capabilities.json");
    stage("storage"); results.storage=storageProbe();
    log("storage",results.storage);
    stage("heap");
    results.heap=heapProbe(); log("heap32MiB",results.heap);
    stage("threads");
    results.threads=threadProbe(); log("pthread",results.threads);
    stage("clocks");
    results.clock=clockProbe(); log("clock",results.clock);
    stage("loopback");
    results.network=networkProbe(); log("loopbackSocket",results.network);
    stage("executable-mapping");
    results.execMap=executableMappingProbe(); log("executableMapping",results.execMap);
    writeReport("/data/ps4java/capabilities.json");
    stage("videoout");
    Display display; results.display=services.video==0?display.open():services.video; log("videoOut",results.display);
    writeReport("/data/ps4java/capabilities.json");
    int user=-1, pad=-1;
    OrbisUserServiceInitializeParams userParams{}; userParams.priority=ORBIS_KERNEL_PRIO_FIFO_LOWEST;
    if(services.user==0) { stage("call sceUserServiceInitialize"); log("sceUserServiceInitialize",sceUserServiceInitialize(&userParams)); }
    int code=services.user==0?sceUserServiceGetInitialUser(&user):services.user;
#ifdef PS4JAVA_JVM_PROTECTION_PROBE
#ifndef PS4JAVA_EMULATOR_SMOKE
    // Read the existing user only. This private pairing input is excluded from
    // diagnostic/USB exports and never printed; no account activation occurs.
    struct { uint64_t before, value, after; } account={0xb625e924761ad083ULL,0,0xb625e924761ad083ULL};
    int accountCode=code?code:sceUserServiceGetNpAccountId(user,&account.value);
    unlink("/data/ps4java/remote-account.bin");
    if(!accountCode && account.value && account.value!=UINT64_MAX &&
       account.before==0xb625e924761ad083ULL && account.after==0xb625e924761ad083ULL) {
        int fd=open("/data/ps4java/remote-account.bin",O_WRONLY|O_CREAT|O_EXCL,0600);
        if(fd<0) accountCode=errno;
        else { if(write(fd,&account.value,sizeof(account.value))!=sizeof(account.value)) accountCode=EIO;
               if(close(fd) && !accountCode) accountCode=errno;
               if(accountCode) unlink("/data/ps4java/remote-account.bin"); }
    } else if(!accountCode) accountCode=EPROTO;
    memset(&account,0,sizeof(account));
    log("remoteAccountReadOnly",accountCode);
#endif
#endif
    results.pad=code;
    if(code==0) { results.pad=services.pad==0?scePadInit():services.pad; if(results.pad==0) { pad=scePadOpen(user,0,0,nullptr); results.pad=pad<0?pad:0; } }
    if(pad>=0) { OrbisPadData initial{}; int read=scePadReadState(pad,&initial); results.pad=read<0?read:initial.connected?0:ENODEV; }
    log("padOpenAndRead",results.pad);
    writeReport("/data/ps4java/capabilities.json");
    if(results.display!=0) { log("fatalDisplay",results.display); if(pad>=0)scePadClose(pad); closeHistoryLog(); if(historyCode)log("run history close failed",historyCode); if(logfile)fclose(logfile); if(usbLogfile)fclose(usbLogfile); for(;;) sceKernelUsleep(100000); }
#ifdef PS4JAVA_MESA_PROBE
    // Present before entering an experimental library so its progress is visible.
    rect(display.frames[display.current],0,0,width,height,0xff0c1425);
    text(display.frames[display.current],70,220,"TESTING NATIVE OPENGL - PLEASE WAIT",0xffedf5ff,3);
    log("graphics loading frame",display.present(1));
#endif
#ifdef PS4JAVA_RUNTIME_DEPENDENCIES
    stage("runtime dependency libffi calls");
    ffiCode=ps4j_ffi_probe(&ffiReport); log("libffiCalls",ffiCode);
    for(unsigned i=0;i<ffiReport.case_count;++i) log(ps4j_ffi_probe_case_name(i),ffiReport.case_codes[i]);
    writeReport("/data/ps4java/capabilities.json");
    stage("runtime dependency zlib compression");
    zlibCode=ps4j_zlib_probe(); log("zlibCompression",zlibCode);
    writeReport("/data/ps4java/capabilities.json");
    stage("runtime dependency OpenJDK math");
    mathCode=ps4j_fdlibm_probe(); log("openjdkMath",mathCode);
    writeReport("/data/ps4java/capabilities.json");
#endif
#ifdef PS4JAVA_LWJGL_CORE
#ifdef PS4JAVA_JVM_FOUNDATION
    stage("runtime JVM memory queries");
    memoryQueryCode=ps4jvm_query_memory(&memoryReport);log("jvmMemoryQueries",memoryQueryCode);
    writeReport("/data/ps4java/capabilities.json");
#ifdef PS4JAVA_JVM_OS_PROBE
    stage("runtime JVM native pools");
    poolCode=ps4jvm_pool_probe(&poolReport);log("jvmNativePools",poolCode);
    writeReport("/data/ps4java/capabilities.json");
#endif
    stage("runtime JDK image reader");
    jimageCode=ps4jvm_image_probe(&imageReport);log("jimageReader",jimageCode);
    writeReport("/data/ps4java/capabilities.json");
#endif
    stage("runtime LWJGL core wrapper ABI");
    lwjglCoreCode=ps4j_lwjgl_core_probe(&lwjglCoreReport,lwjglStage,nullptr);log("lwjglCore",lwjglCoreCode);
    writeReport("/data/ps4java/capabilities.json");
#endif
#ifdef PS4JAVA_MESA_PROBE
    stage("runtime JVM synchronization ABI");
    jvmSyncCode=ps4jvm_sync_probe(&jvmSyncReport);log("jvmSynchronization",jvmSyncCode);
    for(unsigned i=0;i<PS4JVM_SYNC_CASES;++i)log(ps4jvm_sync_case_name(i),jvmSyncReport.case_codes[i]);
    writeReport("/data/ps4java/capabilities.json");
    stage("runtime Mesa software OpenGL");
    unlink("/data/ps4java/mesa-probe.ppm");
    mesaPixels=static_cast<unsigned char*>(calloc(mesaWidth*mesaHeight,4));
    uint64_t mesaBefore=0,mesaAfter=0;
    if(mesaPixels) {
        ps4j_monotonic_nanos(&mesaBefore);
        mesaCode=ps4java_mesa_probe(mesaPixels,mesaWidth,mesaHeight,&mesaReport,mesaStage);
        if(ps4j_monotonic_nanos(&mesaAfter)==0 && mesaAfter>=mesaBefore)mesaProbeMicros=(mesaAfter-mesaBefore)/1000;
        if(mesaCode==0) {mesaImageCode=saveMesaImage();log("Mesa image saved",mesaImageCode);}
    } else mesaCode=ENOMEM;
    log("openGL32",mesaCode);writeReport("/data/ps4java/capabilities.json");
#endif
#ifdef PS4JAVA_JVM_OS_PROBE
    stage("runtime JVM controlled self signal");
#ifdef PS4JAVA_JVM_CONTEXT_PROBE
    signalCode=ps4jvm_context_probe(&contextReport);signalReport=contextReport.signal;
#ifdef PS4JAVA_JVM_PROTECTION_PROBE
    signalCode=contextReport.signal_code;
#endif
#else
    signalCode=ps4jvm_signal_probe(&signalReport);
#endif
    log("jvmSelfSignal",signalCode);
#ifdef PS4JAVA_LIBJAVA_IO_PROBE
    stage("runtime OpenJDK descriptor IO");
    ioCode=ps4jvm_io_probe(&ioReport);log("libjavaFileIo",ioCode);
#ifdef PS4JAVA_FILE_METADATA_PROBE
    stage("runtime OpenJDK file metadata");
    metadataCode=ps4jvm_metadata_probe(&metadataReport);log("libjavaFileMetadata",metadataCode);
#endif
    stage("runtime read-only module metadata audit");
    ps4jvm_address_audit(signalReport.saved_pc,&addressAudit);
#endif
#ifdef PS4JAVA_JVM_IDENTITY_PROBE
    stage("runtime production JVM module identity");
    moduleBridgeCode=ps4jvm_module_bridge_probe(&root,signalReport.saved_pc,&moduleBridgeReport);
    log("jvmProductionModuleBridge",moduleBridgeCode);
#endif
    writeReport("/data/ps4java/capabilities.json");
#endif
#ifdef PS4JAVA_JNI_BOOTSTRAP_PROBE
    stage("JNI_CreateJavaVM begin - production gate retained");
    writeReport("/data/ps4java/capabilities.json");
    bootstrapCode=ps4jvm_bootstrap_probe(&bootstrapReport);
    log("JNI_CreateJavaVM returned",bootstrapReport.return_code);
    log("JVM startup phase",bootstrapReport.startup_phase);
    log("JVM startup memory code",bootstrapReport.memory_code);
    writeReport("/data/ps4java/capabilities.json");
#endif
#ifdef PS4JAVA_EMBEDDED_PREFLIGHT
    embeddedCode=ps4jvm_embedded_preflight(&embeddedReport,stage);
    log("embedded bounded mapping",embeddedReport.mapping_code);
    log("embedded Zero signals",embeddedReport.signal_code);
    log("embedded static JNI symbols",embeddedReport.builtin_code);
    writeReport("/data/ps4java/capabilities.json");
#endif
#ifdef PS4JAVA_ZERO_BOOTSTRAP
    zeroCode=ps4jvm_zero_bootstrap_probe(&zeroReport,mesaStage);
    log("Zero JNI_CreateJavaVM returned",zeroReport.create_code);
    log("Zero Java arithmetic code",zeroReport.arithmetic_code);
    log("Zero JNI callback code",zeroReport.callback_code);
    log("Zero Java GC proof code",zeroReport.gc_code);
    log("Zero Java synchronization stress code",zeroReport.stress_code);
    log("Zero Java ZIP compression code",zeroReport.zip_code);
    log("Zero DestroyJavaVM code",zeroReport.destroy_code);
    writeReport("/data/ps4java/capabilities.json");
#endif
#ifdef PS4JAVA_NIO_METADATA_PROBE
    stage("native NIO file identity checks - no Java NIO execution");
    nioMetadataCode=ps4jvm_nio_metadata_probe("/app0/runtime/lib/modules",zeroReport.image_bytes,
        "/app0/runtime/ps4-java-bootstrap-probe.jar",zeroReport.jar_bytes,&nioMetadataReport);
    log("native NIO stable and distinct file identity",nioMetadataCode);
    for(unsigned i=0;i<4;++i)log("native NIO case",nioMetadataReport.case_codes[i]);
    writeReport("/data/ps4java/capabilities.json");
#endif
    stage("dashboard");
    uint32_t previous=0; int usbPage=0;
    char exportStatus[96]="PRESS SQUARE TO EXPORT LOGS";
    // An unopened VideoOut flip status can already contain flipArg == 0.
    for(int64_t frame=
#ifdef PS4JAVA_MESA_PROBE
        2
#else
        1
#endif
        ;;++frame) {
        OrbisPadData input{};
        if(pad>=0) { int read=scePadReadState(pad,&input); results.pad=read<0?read:input.connected?0:ENODEV; }
        uint32_t pressed=input.buttons & ~previous; previous=input.buttons;
#ifdef PS4JAVA_EMULATOR_SMOKE
        // Compile-time test mode. Production PKGs never synthesize actions.
        if(frame==30) pressed |= ORBIS_PAD_BUTTON_SQUARE;
        if(frame==120) pressed |= ORBIS_PAD_BUTTON_CIRCLE;
#endif
        if(pressed & ORBIS_PAD_BUTTON_CIRCLE) {
            writeReport("/data/ps4java/capabilities.json"); stage("shell-exit-request");
            if(logfile) sceKernelFsync(fileno(logfile));
            if(usbLogfile) sceKernelFsync(fileno(usbLogfile));
            closeHistoryLog();
            if(historyCode)log("run history close failed",historyCode);
            const int exitCode=applicationExit.request();
            if(historyDirectory[0] && !historyLogfile)openHistoryLog("a");
            log("shell exit returned",exitCode);
            snprintf(exportStatus,sizeof(exportStatus),"EXIT RETURNED %d - CLOSE FROM PS MENU",exitCode);
        }
        if(pressed & ORBIS_PAD_BUTTON_TRIANGLE) {
            usbPage=(usbPage+1)%
#ifdef PS4JAVA_JVM_OS_PROBE
                5
#elif defined(PS4JAVA_MESA_PROBE)
                4
#else
                3
#endif
                ; usb.discover(); logUsb();
        }
        if(pressed & ORBIS_PAD_BUTTON_SQUARE) {
            writeReport("/data/ps4java/capabilities.json");
            const bool exported=exportUsb();
            if(exported) {
                char mount[32]; usb.selectedMount(mount,sizeof(mount));
                snprintf(exportStatus,sizeof(exportStatus),"LOGS EXPORTED TO %s/PS4JAVA",mount);
            }
            else snprintf(exportStatus,sizeof(exportStatus),"USB EXPORT FAILED - CODE %d",exportCode);
            log("USB export",exportCode); logUsb();
        }
        if(pressed & ORBIS_PAD_BUTTON_CROSS) {
            results.heap=heapProbe(); results.threads=threadProbe(); results.clock=clockProbe(); results.network=networkProbe();
            log("retest pthread",results.threads); log("retest clock",results.clock); writeReport("/data/ps4java/capabilities.json");
        }
        uint32_t* pixels=display.frames[display.current];
        rect(pixels,0,0,width,height,0xff0c1425); rect(pixels,45,45,1190,95,0xff172843);
        text(pixels,70,65,"PS4 JAVA - DIAGNOSTICS " PS4JAVA_APP_VERSION,0xffedf5ff,4);
        text(pixels,70,110,"BASE PS4 FW 11.00 - ON-CONSOLE DIAGNOSTICS",0xffa8b7ce,2);
#ifdef PS4JAVA_JVM_OS_PROBE
        if(usbPage==4) {
            char line[120];
            text(pixels,70,160,"JVM MEMORY AND CONTROLLED SIGNAL DETAILS",0xffedf5ff,2);
            snprintf(line,sizeof(line),"JIMAGE %s - FOUR NATIVE READ CASES",jimageCode==0?"PASS":"FAIL");text(pixels,70,200,line,0xff56dfaf,2);
            snprintf(line,sizeof(line),"BSD MEMORY COUNTERS CODE %d",memoryQueryCode);text(pixels,70,240,line,0xffffad66,2);
            snprintf(line,sizeof(line),"NATIVE POOL QUERY CODE %d - CANARIES %s",poolCode,poolReport.canaries_intact?"PASS":"FAIL");text(pixels,70,280,line,0xffedf5ff,2);
            snprintf(line,sizeof(line),"DIRECT CAPACITY MB %llu - LARGEST MB %llu",(unsigned long long)(poolReport.direct_capacity/1048576),(unsigned long long)(poolReport.direct_largest_bytes/1048576));text(pixels,70,320,line,0xffedf5ff,2);
            snprintf(line,sizeof(line),"FLEXIBLE AVAILABLE MB %llu",(unsigned long long)(poolReport.flexible_available/1048576));text(pixels,70,360,line,0xffedf5ff,2);
            snprintf(line,sizeof(line),"SELF SIGNAL CODE %d - DELIVERED %u",signalCode,signalReport.delivered);text(pixels,70,400,line,0xffedf5ff,2);
            snprintf(line,sizeof(line),"CONTEXT MATCH %s - RESTORE CODE %d",signalReport.context_layout_matches?"YES":"NO",signalReport.restore_code);text(pixels,70,440,line,0xffedf5ff,2);
#ifdef PS4JAVA_JVM_CONTEXT_PROBE
            snprintf(line,sizeof(line),"PREFIX %u - SELECTORS %s - EXEC MAP %s",contextReport.context_base_bytes,contextReport.selectors_match?"PASS":"FAIL",contextReport.pc_executable_mapping?"PASS":"FAIL");text(pixels,70,460,line,0xffedf5ff,2);
#ifdef PS4JAVA_JVM_MODULE_PROBE
#ifdef PS4JAVA_JVM_IDENTITY_PROBE
            snprintf(line,sizeof(line),"JVM MODULE BRIDGE %s %u/%u",moduleBridgeCode==0?"PASS":"FAIL",moduleBridgeReport.completed,moduleBridgeReport.requested);text(pixels,70,480,line,moduleBridgeCode==0?0xff56dfaf:0xffffad66,2);
#else
            snprintf(line,sizeof(line),"MODULE PC %s - CONTROL %s - LIST %d",contextReport.pc_executable_module?"PASS":"FAIL",contextReport.control_executable_module?"PASS":"FAIL",contextReport.module_list_code);text(pixels,70,480,line,0xffedf5ff,2);
#endif
#endif
#endif
#ifdef PS4JAVA_JVM_MODULE_PROBE
#ifdef PS4JAVA_JVM_PROTECTION_PROBE
            snprintf(line,sizeof(line),"RANGES %s - MODULE %s SIZE %llu",contextReport.address_code==0?"PASS":"FAIL",contextReport.module_failure_reason?contextReport.module_failure_reason:"NONE",(unsigned long long)contextReport.module_returned_size);text(pixels,70,500,line,0xffedf5ff,2);
#else
            snprintf(line,sizeof(line),"VIRTUAL QUERY CODE %d - INFO CODE %d",contextReport.mapping_code,contextReport.module_info_code);text(pixels,70,500,line,0xffedf5ff,2);
#endif
#ifdef PS4JAVA_LIBJAVA_IO_PROBE
            snprintf(line,sizeof(line),"JAVA FILE IO %s %u/7 - PENDING CODE %d",ioCode==0?"PASS":"FAIL",ioReport.completed_cases,ioReport.pending_code);text(pixels,70,526,line,ioCode==0?0xff56dfaf:0xffffad66,2);
#else
            text(pixels,70,526,"NATIVE PLAY LOCKED - JAVA VM NOT STARTED",0xffffad66,2);
#endif
#else
            text(pixels,70,488,"NATIVE PLAY LOCKED - JAVA VM NOT STARTED",0xffffad66,2);
#endif
        } else
#endif
#ifdef PS4JAVA_MESA_PROBE
        if(usbPage==3) {
            text(pixels,70,155,"NATIVE MESA OPENGL - 640 X 360",0xffedf5ff,2);
            if(mesaPixels && mesaCode==0) for(int y=0;y<mesaHeight;++y)for(int x=0;x<mesaWidth;++x) {
                const unsigned char* p=mesaPixels+4*(y*mesaWidth+x);
                pixels[(180+y)*width+320+x]=0xff000000U|(uint32_t(p[0])<<16)|(uint32_t(p[1])<<8)|p[2];
            }
            else text(pixels,70,230,"GRAPHICS PROBE FAILED - FTP LOGS HAVE THE STAGE",0xffffad66,2);
        } else
#endif
        if(usbPage) {
            text(pixels,70,160,usbPage==1 ? "SANDBOX USB PATHS /USB0 TO /USB7" : "GLOBAL USB PATHS /MNT/USB0 TO /MNT/USB7",0xffedf5ff,2);
            text(pixels,70,196,"SLOT    MOUNT STAT     NATIVE MARKER    LIBC    FINAL PHASE",0xffa8b7ce,2);
            for(int slot=0;slot<DiagnosticUsb::slots;++slot) {
                const int i=(usbPage-1)*DiagnosticUsb::slots+slot;
                char detail[160];
                snprintf(detail,sizeof(detail),"USB%d    %d    %d    %d    %s %d",
                    slot,usb.mountCodes[i],usb.markerCodes[i],usb.stdioCodes[i],usb.phases[i],usb.codes[i]);
                text(pixels,70,230+slot*32,detail,usb.codes[i]==0?0xff56dfaf:0xffffad66,2);
            }
            char mount[32]; usb.selectedMount(mount,sizeof(mount));
            char context[100]; snprintf(context,sizeof(context),"SANDBOX %d    SELECTED %s",usb.sandbox,usb.selected<0 ? "NONE" : mount);
            text(pixels,70,504,context,0xffedf5ff,2);
        } else {
        row(pixels,165,"VIDEOOUT",results.display); row(pixels,204,"DUALSHOCK INPUT",results.pad);
        row(pixels,243,"PROFILE STORAGE",results.storage); row(pixels,282,"32 MB HEAP",results.heap);
        row(pixels,321,"THREAD JOIN",results.threads); row(pixels,360,"MONOTONIC AND WALL CLOCK",results.clock);
        row(pixels,399,"LOOPBACK NETWORK",results.network); row(pixels,438,"EXECUTABLE MAPPING",results.execMap);
#ifdef PS4JAVA_RUNTIME_DEPENDENCIES
        char deps[120]; snprintf(deps,sizeof(deps),"FFI CALLS %s   ZIP %s   OPENJDK MATH %s",ffiCode==0?"PASS":"FAIL",zlibCode==0?"PASS":"FAIL",mathCode==0?"PASS":"FAIL");
        text(pixels,70,480,deps,ffiCode==0&&zlibCode==0&&mathCode==0?0xff56dfaf:0xffffad66,2);
#else
        text(pixels,70,480,"JAVA17 - UNAVAILABLE / OPENGL32 - UNAVAILABLE",0xffffad66,2);
#endif
#ifdef PS4JAVA_MESA_PROBE
        char graphics[128];snprintf(graphics,sizeof(graphics),"OPENGL32 %s - %s - TRIANGLE FOR PAGES",mesaCode==0?"PASS":"FAIL",mesaReport.renderer);
        text(pixels,70,506,graphics,mesaCode==0?0xff56dfaf:0xffffad66,2);
        char sync[100];snprintf(sync,sizeof(sync),
#ifdef PS4JAVA_ZERO_BOOTSTRAP
            "JAVA %s JNI %s GC %s STRESS %s ZIP %s",
            zeroReport.java_executed&&zeroReport.arithmetic_code==0?"PASS":"FAIL",
            zeroReport.callback_code==0&&zeroReport.callback_calls==1?"PASS":"FAIL",
            zeroReport.gc_collection_proven?"PASS":"PENDING",
            zeroReport.stress_synchronization_proven?"PASS":"PENDING",
            zeroReport.zip_attempted&&zeroReport.zip_returned&&zeroReport.zip_code==0&&zeroReport.zip_result==127?"PASS":"PENDING"
#elif defined(PS4JAVA_JNI_BOOTSTRAP_PROBE)
            "JNI STARTUP %s - PHASE %d - MEMORY CODE %d",bootstrapCode==0?"BLOCKED":"FAILED",bootstrapReport.startup_phase,bootstrapReport.memory_code
#elif defined(PS4JAVA_EMBEDDED_PREFLIGHT)
            "32MB %d - ZERO SIGNAL %d - STATIC JNI %u/4",embeddedReport.mapping_code,embeddedReport.signal_code,embeddedReport.symbols_checked
#elif defined(PS4JAVA_JVM_FOUNDATION)
            "SYNC %s - LWJGL %s - JIMAGE %s - JAVA PENDING",jvmSyncCode==0?"PASS":"FAIL",lwjglCoreCode==0?"PASS":"FAIL",jimageCode==0?"PASS":"FAIL"
#elif defined(PS4JAVA_LWJGL_CORE)
            "SYNC %s - LWJGL CORE %s - JAVA17 PENDING",jvmSyncCode==0?"PASS":"FAIL",lwjglCoreCode==0?"PASS":"FAIL"
#else
            "SYNC %s - JAVA17 PENDING - NATIVE PLAY LOCKED",jvmSyncCode==0?"PASS":"FAIL"
#endif
        );
        text(pixels,70,532,sync,0xffffad66,2);
#else
        text(pixels,70,512,"NATIVE PLAY LOCKED - RUNTIME PORTS REQUIRED",0xffffad66,2);
#endif
        }
        char padLine[128]; snprintf(padLine,sizeof(padLine),"BUTTONS %u  STICKS %u %u %u %u",input.buttons,input.leftStick.x,input.leftStick.y,input.rightStick.x,input.rightStick.y);
#ifdef PS4JAVA_NIO_METADATA_PROBE
        char nioLine[112];snprintf(nioLine,sizeof(nioLine),"NATIVE FILE IDS %s %u/4 - JAVA NIO PENDING",nioMetadataCode==0?"PASS":"FAIL",nioMetadataReport.completed_cases);
        text(pixels,70,556,nioLine,nioMetadataCode==0?0xff56dfaf:0xffffad66,2);
        text(pixels,70,580,padLine,0xff56dfaf,2);
#else
        text(pixels,70,560,padLine,0xff56dfaf,2);
#endif
        text(pixels,70,596,exportStatus,0xffa8b7ce,2);
        char usbCodes[112]; snprintf(usbCodes,sizeof(usbCodes),"USB0 CODE %d    USB1 CODE %d",usb.codes[0],usb.codes[1]);
        text(pixels,70,623,usbCodes,0xffa8b7ce,2);
        text(pixels,70,650,"X RETEST   SQUARE EXPORT   TRIANGLE USB   CIRCLE EXIT",0xffedf5ff,2);
        results.display=display.present(frame); if(results.display!=0) {log("flipFailure",results.display);for(;;) sceKernelUsleep(100000);}
    }
}
