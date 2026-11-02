#include "runtime.h"
#include <stdio.h>
#include <stdlib.h>
unsigned long long sceKernelGetProcessTime(void){static unsigned long long now;return now+=100;}
int main(int argc,char** argv){int code=ps4java_runtime_load();if(argc!=2)return 2;int want=atoi(argv[1]);if((code!=0)!=(want!=0))return 3;
 if(!code){ps4java_startup_marker("host_reference");ps4java_runtime_json(stdout);}
 printf("\nRUNTIME_CONFIG_REFERENCE_PASS code=%d\n",code);return 0;}
