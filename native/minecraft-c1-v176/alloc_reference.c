#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <stdint.h>
#include <pthread.h>
#define check(good) do {if(!(good)){fprintf(stderr,"FAIL line %d live=%llu\n",__LINE__,(unsigned long long)live);exit(1);}} while(0)
void* __real_malloc(size_t n){if(n==SIZE_MAX){errno=ENOMEM;return NULL;}void* p=malloc(n);errno=EDOM;return p;}
void* __real_calloc(size_t a,size_t b){void* p=calloc(a,b);errno=EDOM;return p;}
void* __real_realloc(void* p,size_t n){if(n==SIZE_MAX){errno=ENOMEM;return NULL;}return realloc(p,n);}
void __real_free(void* p){free(p);}
void* __real_memalign(size_t a,size_t n){return malloc(n);}
#include "native_alloc.c"
static void* work(void* ignored){for(int i=0;i<20000;i++){void* p=__wrap_malloc(32+(i%512));check(p!=NULL&&errno==EDOM);memset(p,42,32);p=__wrap_realloc(p,1024);check(p!=NULL);__wrap_free(p);}return NULL;}
int main(void){
 char* p=__wrap_malloc(32);check(p&&live==32);memset(p,42,32);check(!__wrap_realloc(p,SIZE_MAX)&&errno==ENOMEM&&live==32&&p[0]==42);__wrap_free(p);check(!live);
 void* a=__wrap_calloc(8,16);check(a&&live==128);__wrap_free(a);check(!live);
 pthread_t threads[4];for(int i=0;i<4;i++)check(!pthread_create(&threads[i],NULL,work,NULL));for(int i=0;i<4;i++)check(!pthread_join(threads[i],NULL));
 check(!live&&!occupied&&!overflow&&!unknown&&failures==1);puts("ALLOC_REFERENCE_PASS 80000 concurrent allocation/reallocation/free cycles");ps4java_native_alloc_json(stdout);putchar('\n');return 0;
}
