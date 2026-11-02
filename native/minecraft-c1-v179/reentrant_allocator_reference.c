/* Deliberately reproduce the actual target libc composition, not Windows realloc. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
void* __wrap_malloc(size_t);
void __wrap_free(void*);
void* __real_malloc(size_t n){return malloc(n);}
void* __real_calloc(size_t a,size_t b){return calloc(a,b);}
void __real_free(void* p){free(p);}
void* __real_memalign(size_t a,size_t n){(void)a;return malloc(n);}
void* __real_realloc(void* p,size_t n){
 /* OpenOrbis realloc(NULL,n) tail-calls malloc; --wrap redirects that internal call. */
 if(!p){puts("TARGET_LIBC_REALLOC_ENTERED_REENTRANT_MALLOC");fflush(stdout);return __wrap_malloc(n);}
 return realloc(p,n);
}
#include "../minecraft-c1-v176/native_alloc.c"
int main(void){puts("REGRESSION_BEGIN");fflush(stdout);void* p=__wrap_realloc(NULL,128);__wrap_free(p);puts("UNEXPECTED_RETURN");return 1;}
