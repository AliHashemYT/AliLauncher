/* SIGKILL is uncatchable. Only a delivered SIGTERM requests cooperative quit. */
#include "runtime.h"
#include "orbis_zero_signals.h"
#include <errno.h>
#include <unistd.h>
#include <signal.h>
extern int native_action(int,const Ps4jvmZeroSignalAction*,Ps4jvmZeroSignalAction*) __asm__("sigaction");
static volatile sig_atomic_t requested;
static void requested_quit(int sig,void* info,void* context){(void)info;(void)context;int saved=errno;requested=sig;errno=saved;}
int ps4java_shutdown_install(void){
 Ps4jvmZeroSignalAction action={0},old={0},back={0};action.handler=requested_quit;action.flags=64|2;
 if(native_action(15,&action,&old))return errno?errno:EIO;
 if(native_action(15,0,&back)||back.handler!=action.handler){native_action(15,&old,0);return EPROTO;}
 return 0;
}
int ps4java_shutdown_signal(void){return requested;}
