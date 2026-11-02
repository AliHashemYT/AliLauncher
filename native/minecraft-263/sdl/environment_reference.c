/* PC reference: actual upstream SDL environment/hash/TLS/locks; host libc seam. */
#define SDL_MAIN_HANDLED 1
#include <SDL3/SDL.h>
#include "thread/SDL_thread_c.h"
#include "stdlib/SDL_getenv_c.h"
#include "SDL_orbisenvironment.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <unistd.h>
#include <errno.h>
#undef SDL_memcpy
#undef SDL_memset
/* Windows CRT adapter only: the native target links real musl setenv/unsetenv. */
int ali_reference_setenv(const char *name,const char *value,int overwrite){
    if(!name||!*name||strchr(name,'=')||!value){errno=EINVAL;return -1;}
    if(!overwrite&&getenv(name))return 0;
    return _putenv_s(name,value);
}
int ali_reference_unsetenv(const char *name){return _putenv_s(name,"");}
void *SDL_malloc(size_t n){return malloc(n);}
void *SDL_calloc(size_t a,size_t b){return calloc(a,b);}
void *SDL_realloc(void *p,size_t n){return realloc(p,n);}
void SDL_free(void *p){free(p);}
char *SDL_strdup(const char *s){return _strdup(s);}
size_t SDL_strlen(const char *s){return strlen(s);}
int SDL_strcmp(const char *a,const char *b){return strcmp(a,b);}
int SDL_strncmp(const char *a,const char *b,size_t n){return strncmp(a,b,n);}
char *SDL_strchr(const char *s,int c){return (char*)strchr(s,c);}
void *SDL_memcpy(void *d,const void *s,size_t n){return memcpy(d,s,n);}
void *SDL_memset(void *d,int c,size_t n){return memset(d,c,n);}
int SDL_memcmp(const void *a,const void *b,size_t n){return memcmp(a,b,n);}
int SDL_vsnprintf(char *d,size_t n,const char *f,va_list a){return vsnprintf(d,n,f,a);}
int SDL_vasprintf(char **d,const char *f,va_list a){
    va_list b;va_copy(b,a);int n=vsnprintf(NULL,0,f,b);va_end(b);
    if(n<0)return n;*d=malloc((size_t)n+1);if(!*d)return -1;return vsnprintf(*d,(size_t)n+1,f,a);
}
int SDL_asprintf(char **d,const char *f,...){va_list a;va_start(a,f);int n=SDL_vasprintf(d,f,a);va_end(a);return n;}
SDL_ThreadID SDL_GetCurrentThreadID(void){return (SDL_ThreadID)pthread_self();}
void SDL_Delay(Uint32 ms){usleep((unsigned long)ms*1000);}
void SDL_WaitCondition(SDL_Condition *c,SDL_Mutex *m){(void)SDL_WaitConditionTimeoutNS(c,m,-1);}
bool SDL_object_validation=true;
static char error[512];
bool SDL_SetError(const char *format,...){va_list a;va_start(a,format);vsnprintf(error,sizeof(error),format,a);va_end(a);return false;}
const char *SDL_GetError(void){return error;}
static unsigned checks;
static void check(int ok,const char *what){++checks;if(checks<12)fprintf(stderr,"CHECK %u %s\n",checks,what);if(!ok){fprintf(stderr,"FAIL %s: %s\n",what,SDL_GetError());exit(33);}}
int main(void){
    fputs("START actual environment reference\n",stderr);fflush(stderr);
#ifdef ALI_SDL_MUTEX_REFERENCE
    extern int ali_sdl_reference_check_mutex_abi(void);
    check(!ali_sdl_reference_check_mutex_abi(),"native pointer attribute adapter, canaries and failures");
#endif
    const char *name="ALILAUNCHER_SDL_ENV_REFERENCE";
    check(!ali_reference_setenv(name,"before-snapshot",1),"libc seed");
    SDL_Environment *env=SDL_GetEnvironment();check(env!=NULL,"genuine snapshot created");
    check(SDL_getenv(name)&&!strcmp(SDL_getenv(name),"before-snapshot"),"snapshot imports libc");
    check(!ali_reference_setenv(name,"after-snapshot",1),"libc changed");
    check(!strcmp(getenv(name),"after-snapshot"),"native getter changed");
    check(!strcmp(SDL_getenv(name),"before-snapshot"),"plain libc write leaves old SDL snapshot");
    check(!AliSDL_SyncProcessEnvironment(name),"real adapter synchronizes");
    check(!strcmp(SDL_getenv(name),"after-snapshot"),"SDL getter changed");
    for(unsigned i=0;i<1000;i++){
        char value[32];snprintf(value,sizeof(value),"resolution-%u",i);
        check(!AliSDL_SetProcessEnvironment(name,value),"repeat set");
        check(!strcmp(getenv(name),value)&&!strcmp(SDL_getenv(name),value),"two genuine getters");
    }
    check(AliSDL_SetProcessEnvironment(NULL,"x")==EINVAL,"null name rejected");
    check(AliSDL_SetProcessEnvironment("","x")==EINVAL,"empty name rejected");
    check(AliSDL_SetProcessEnvironment("bad=name","x")==EINVAL,"unsafe name rejected");
    check(AliSDL_SetProcessEnvironment(name,NULL)==EINVAL,"null value rejected");
    check(AliSDL_SyncProcessEnvironment("ALILAUNCHER_SDL_ENV_MISSING")==ENOENT,"missing native value is failure");
    SDL_Environment *isolated=SDL_CreateEnvironment(false);check(isolated!=NULL,"isolated environment");
    check(SDL_SetEnvironmentVariable(isolated,"ONLY","one",true),"isolated insert");
    check(!SDL_getenv("ONLY"),"isolated not global");
    check(SDL_SetEnvironmentVariable(isolated,"ONLY","two",false),"no overwrite");
    check(!strcmp(SDL_GetEnvironmentVariable(isolated,"ONLY"),"one"),"old value retained");
    check(SDL_UnsetEnvironmentVariable(isolated,"ONLY"),"unset");
    check(SDL_GetEnvironmentVariable(isolated,"ONLY")==NULL,"absent");SDL_DestroyEnvironment(isolated);
    SDL_QuitEnvironment();SDL_QuitTLSData();ali_reference_unsetenv(name);
    printf("SDL_ENV_REFERENCE_OK checks=%u stale_snapshot_reproduced=1 real_adapter=1 real_hashtable=1 real_TLS=1\n",checks);
}
