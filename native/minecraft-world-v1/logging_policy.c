#include "logging_policy.h"
#include <errno.h>
#include <string.h>
/* GNM's allowed result is a boolean, not a zero-success errno API. The raw
 * value in the log stays unchanged. Only sampling/sync classification changes. */
int ps4java_game_trace_classification(const char* operation,int code){
 if(operation&&!strcmp(operation,"after-sceGnmAreSubmitsAllowed"))return code==1?0:EACCES;
 return code;
}
int ps4java_game_trace_sync(const char* operation,int code,int game){
 if(!game)return 1;
 return code!=0||(operation&&(!strcmp(operation,"shell-exit-request")||!strcmp(operation,"startup-unresponsive-recovery")));
}
