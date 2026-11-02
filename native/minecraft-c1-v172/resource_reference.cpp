#include <pthread.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
extern "C" {
int __wrap_pthread_create(pthread_t*,const pthread_attr_t*,void*(*)(void*),void*);
int __wrap_pthread_attr_init(pthread_attr_t*);int __wrap_pthread_attr_destroy(pthread_attr_t*);
int __wrap_pthread_mutex_init(pthread_mutex_t*,const pthread_mutexattr_t*);int __wrap_pthread_mutex_destroy(pthread_mutex_t*);
int __wrap_pthread_cond_init(pthread_cond_t*,const pthread_condattr_t*);int __wrap_pthread_cond_destroy(pthread_cond_t*);
void ps4java_thread_budget_json(FILE*);
}
static int response,checks;
static void check(bool ok){assert(ok);++checks;}
extern "C" int __real_pthread_create(pthread_t*,const pthread_attr_t*,void*(*)(void*),void*){errno=91;return response;}
extern "C" int __real_pthread_attr_init(pthread_attr_t*){errno=92;return response;}
extern "C" int __real_pthread_attr_destroy(pthread_attr_t*){errno=93;return response;}
extern "C" int __real_pthread_mutex_init(pthread_mutex_t*,const pthread_mutexattr_t*){errno=94;return response;}
extern "C" int __real_pthread_mutex_destroy(pthread_mutex_t*){errno=95;return response;}
extern "C" int __real_pthread_cond_init(pthread_cond_t*,const pthread_condattr_t*){errno=96;return response;}
extern "C" int __real_pthread_cond_destroy(pthread_cond_t*){errno=97;return response;}
int main(){pthread_t t={};pthread_attr_t a={};pthread_mutex_t m={};pthread_cond_t c={};
 for(int code:{0,12,35,int(0x8002000cU),int(0x80020104U)}){
  response=code;check(__wrap_pthread_create(&t,nullptr,nullptr,nullptr)==code&&errno==91);
  check(__wrap_pthread_attr_init(&a)==code&&errno==92);check(__wrap_pthread_attr_destroy(&a)==code&&errno==93);
  check(__wrap_pthread_mutex_init(&m,nullptr)==code&&errno==94);check(__wrap_pthread_mutex_destroy(&m)==code&&errno==95);
  check(__wrap_pthread_cond_init(&c,nullptr)==code&&errno==96);check(__wrap_pthread_cond_destroy(&c)==code&&errno==97);
 }
 ps4java_thread_budget_json(stdout);printf("\nNATIVE_RESOURCE_REFERENCE_PASS checks=%d targetFirmwareResponsesInjected=true\n",checks);
}
