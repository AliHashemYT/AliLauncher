/* Observe native resource failures without changing their return codes. */
#include "runtime.h"
#include <pthread.h>
#include <stdatomic.h>
#include <errno.h>
static _Atomic unsigned long long attempts,created,failed,attrs,attrs_failed,attrs_destroyed,mutexes,mutex_failed,mutex_destroyed,conds,cond_failed,cond_destroyed;
static _Atomic int last_create_code,last_attr_code,last_mutex_code,last_cond_code;
static _Atomic unsigned long long last_stack;
extern int __real_pthread_create(pthread_t*,const pthread_attr_t*,void*(*)(void*),void*);
extern int __real_pthread_attr_init(pthread_attr_t*);extern int __real_pthread_attr_destroy(pthread_attr_t*);
extern int __real_pthread_mutex_init(pthread_mutex_t*,const pthread_mutexattr_t*);extern int __real_pthread_mutex_destroy(pthread_mutex_t*);
extern int __real_pthread_cond_init(pthread_cond_t*,const pthread_condattr_t*);extern int __real_pthread_cond_destroy(pthread_cond_t*);
int __wrap_pthread_create(pthread_t* t,const pthread_attr_t* a,void*(*fn)(void*),void* p){
 atomic_fetch_add(&attempts,1);size_t size=0;if(a)pthread_attr_getstacksize(a,&size);atomic_store(&last_stack,size);
 int code=__real_pthread_create(t,a,fn,p),saved=errno;atomic_store(&last_create_code,code);atomic_fetch_add(code?&failed:&created,1);errno=saved;return code;
}
int __wrap_pthread_attr_init(pthread_attr_t* a){int code=__real_pthread_attr_init(a),saved=errno;atomic_fetch_add(&attrs,1);if(code){atomic_fetch_add(&attrs_failed,1);atomic_store(&last_attr_code,code);}errno=saved;return code;}
int __wrap_pthread_attr_destroy(pthread_attr_t* a){int code=__real_pthread_attr_destroy(a),saved=errno;if(!code)atomic_fetch_add(&attrs_destroyed,1);errno=saved;return code;}
int __wrap_pthread_mutex_init(pthread_mutex_t* m,const pthread_mutexattr_t* a){int code=__real_pthread_mutex_init(m,a),saved=errno;atomic_fetch_add(&mutexes,1);if(code){atomic_fetch_add(&mutex_failed,1);atomic_store(&last_mutex_code,code);}errno=saved;return code;}
int __wrap_pthread_mutex_destroy(pthread_mutex_t* m){int code=__real_pthread_mutex_destroy(m),saved=errno;if(!code)atomic_fetch_add(&mutex_destroyed,1);errno=saved;return code;}
int __wrap_pthread_cond_init(pthread_cond_t* c,const pthread_condattr_t* a){int code=__real_pthread_cond_init(c,a),saved=errno;atomic_fetch_add(&conds,1);if(code){atomic_fetch_add(&cond_failed,1);atomic_store(&last_cond_code,code);}errno=saved;return code;}
int __wrap_pthread_cond_destroy(pthread_cond_t* c){int code=__real_pthread_cond_destroy(c),saved=errno;if(!code)atomic_fetch_add(&cond_destroyed,1);errno=saved;return code;}
void ps4java_thread_budget_json(FILE* f){fprintf(f,",\"nativeThreadResources\":{\"createAttempts\":%llu,\"created\":%llu,\"createFailures\":%llu,\"lastCreateCodeRaw\":%d,\"lastRequestedStackBytes\":%llu,\"attrInitCalls\":%llu,\"attrInitFailures\":%llu,\"attrDestroyed\":%llu,\"lastAttrCodeRaw\":%d,\"mutexInitCalls\":%llu,\"mutexInitFailures\":%llu,\"mutexDestroyed\":%llu,\"lastMutexCodeRaw\":%d,\"condInitCalls\":%llu,\"condInitFailures\":%llu,\"condDestroyed\":%llu,\"lastCondCodeRaw\":%d,\"javaStackSettingMiB\":2,\"kernelInternalPoolRequestedBytes\":4194304,\"kernelInternalPoolActualSizeVerified\":false,\"scope\":\"wrapped_calls_not_all_kernel_allocations_or_live_thread_count\"}",atomic_load(&attempts),atomic_load(&created),atomic_load(&failed),atomic_load(&last_create_code),atomic_load(&last_stack),atomic_load(&attrs),atomic_load(&attrs_failed),atomic_load(&attrs_destroyed),atomic_load(&last_attr_code),atomic_load(&mutexes),atomic_load(&mutex_failed),atomic_load(&mutex_destroyed),atomic_load(&last_mutex_code),atomic_load(&conds),atomic_load(&cond_failed),atomic_load(&cond_destroyed),atomic_load(&last_cond_code));}
