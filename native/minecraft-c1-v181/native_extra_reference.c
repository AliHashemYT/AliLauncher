#include <jni.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include "../native-performance-v164/abi.h"
extern void Java_java_net_DatagramPacket_init(JNIEnv*,jclass);
extern jlong Java_org_ps4java_launch_ChunkTimings_threadCpuNanos(JNIEnv*,jclass);
static int fail_at,calls,mode;
static void check(int v,const char* m){if(!v){fprintf(stderr,"FAILED %s\n",m);exit(2);}}
static jfieldID JNICALL field(JNIEnv* e,jclass c,const char* name,const char* desc){
 (void)e;(void)c;const char* names[]={"address","port","buf","offset","length","bufLength"};const char* types[]={"Ljava/net/InetAddress;","I","[B","I","I","I"};
 check(calls<6&&!strcmp(name,names[calls])&&!strcmp(desc,types[calls]),"real packet JNI fields and descriptors");calls++;
 return calls==fail_at?NULL:(jfieldID)(uintptr_t)calls;
}
int clock_reference_rusage(int who,void* data){
 check(who==1,"thread selector is public BSD RUSAGE_THREAD");calls++;Ps4jPerfRusage r={0};r.user.seconds=2;r.user.microseconds=123;r.system.seconds=1;r.system.microseconds=456;
 if(mode==1){errno=EINVAL;return -1;}if(mode==3)r.user.microseconds=1000000;memcpy(data,&r,sizeof(r));if(mode==2)((unsigned char*)data)[200]=0;return 0;
}
int main(int argc,char** argv){
 if(argc>1){mode=atoi(argv[1]);errno=357;jlong result=Java_org_ps4java_launch_ChunkTimings_threadCpuNanos(NULL,NULL);check(errno==357,"CPU clock preserves errno");check(result==(mode?-1:3000579000LL),"valid result or explicit unavailable");if(mode){check(Java_org_ps4java_launch_ChunkTimings_threadCpuNanos(NULL,NULL)==-1&&calls==1,"invalid ABI disables future queries");}puts("THREAD_CLOCK_PASS");return 0;}
 struct JNINativeInterface_ table={0};table.GetFieldID=field;JNIEnv env=&table;
 for(fail_at=0;fail_at<=6;fail_at++){calls=0;Java_java_net_DatagramPacket_init(&env,(jclass)(uintptr_t)1);check(calls==(fail_at?fail_at:6),"failed field lookup stops immediately");}
 puts("DATAGRAM_PACKET_ACTUAL_BODY_PASS fields=6 failure_cases=6");return 0;
}
