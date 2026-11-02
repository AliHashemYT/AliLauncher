/* PC reference: real upstream SDL locks/atomics, actual pthread contention. */
#define SDL_MAIN_HANDLED 1
#include <SDL3/SDL.h>
#include <pthread.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdarg.h>
#include <unistd.h>
#include <stdint.h>
#include <stdatomic.h>
#include "thread/SDL_thread_c.h"
void* SDL_malloc(size_t n){return malloc(n);}
void* SDL_calloc(size_t n,size_t bytes){return calloc(n,bytes);}
void SDL_free(void* p){free(p);}
bool SDL_SetError(const char* format,...){(void)format;fputs("Unexpected native reference error\n",stderr);abort();}
SDL_ThreadID SDL_GetCurrentThreadID(void){return (SDL_ThreadID)pthread_self();}
void SDL_WaitCondition(SDL_Condition* c,SDL_Mutex* m){(void)SDL_WaitConditionTimeoutNS(c,m,-1);}
static SDL_RWLock* lock;
static atomic_int ready,go,wrote,failed,active_readers,active_writers;
static int value;
static void check(int value){if(!value)exit(33);}
static void* reader(void* unused){
    (void)unused;atomic_fetch_add(&ready,1);while(!atomic_load(&go))usleep(100);
    for(int i=0;i<5000;i++){SDL_LockRWLockForReading(lock);atomic_fetch_add(&active_readers,1);
        if(atomic_load(&active_writers))atomic_store(&failed,1);
        int a=value;int b=value;if(a!=b)atomic_store(&failed,1);
        atomic_fetch_sub(&active_readers,1);SDL_UnlockRWLock(lock);}return NULL;
}
static void* writer(void* unused){
    (void)unused;atomic_fetch_add(&ready,1);while(!atomic_load(&go))usleep(100);
    for(int i=0;i<5000;i++){SDL_LockRWLockForWriting(lock);
        if(atomic_fetch_add(&active_writers,1)||atomic_load(&active_readers))atomic_store(&failed,1);
        ++value;atomic_fetch_sub(&active_writers,1);SDL_UnlockRWLock(lock);}atomic_fetch_add(&wrote,1);return NULL;
}
int main(void){
    SDL_LockRWLockForReading(NULL);SDL_LockRWLockForWriting(NULL);SDL_UnlockRWLock(NULL);SDL_DestroyRWLock(NULL);
    check(SDL_TryLockRWLockForReading(NULL)&&SDL_TryLockRWLockForWriting(NULL));
    lock=SDL_CreateRWLock();check(lock!=NULL);SDL_LockRWLockForReading(lock);
    check(!SDL_TryLockRWLockForWriting(lock));check(SDL_TryLockRWLockForReading(lock));SDL_UnlockRWLock(lock);SDL_UnlockRWLock(lock);
    SDL_LockRWLockForWriting(lock);SDL_LockRWLockForWriting(lock);SDL_UnlockRWLock(lock);SDL_UnlockRWLock(lock);
    pthread_t ts[6];for(int i=0;i<6;i++)check(!pthread_create(&ts[i],NULL,i<4?reader:writer,NULL));
    while(atomic_load(&ready)!=6)usleep(100);atomic_store(&go,1);for(int i=0;i<6;i++)check(!pthread_join(ts[i],NULL));
    check(!atomic_load(&failed)&&atomic_load(&wrote)==2&&value==10000);SDL_DestroyRWLock(lock);
    puts("SDL_RWLOCK_REFERENCE_OK readers=4 writers=2 operations=30000 writes=10000 null_noop=1 exclusion=1 shared=1");
}
