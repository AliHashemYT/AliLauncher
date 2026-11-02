/* AliLauncher by AliHashemYT. SDL owns a separate environment snapshot.
 * https://wiki.libsdl.org/SDL3/SDL_GetEnvironment
 * Plain setenv does not update a snapshot which already exists. Explicitly
 * update the genuine SDL table, preserving its locking and persistent strings.
 * This adapter is scoped to the new SDL port; existing JVM/Mesa/GLFW unchanged.
 */
#define SDL_MAIN_HANDLED 1
#include <SDL3/SDL.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include "SDL_orbisenvironment.h"

static int valid(const char *name){return name&&*name&&!strchr(name,'=');}
int AliSDL_SyncProcessEnvironment(const char *name){
    if(!valid(name))return EINVAL;
    const char *actual=getenv(name);if(!actual)return ENOENT;
    SDL_Environment *env=SDL_GetEnvironment();if(!env)return ENOMEM;
    if(!SDL_SetEnvironmentVariable(env,name,actual,true))return EIO;
    const char *cached=SDL_GetEnvironmentVariable(env,name);
    if(!cached||strcmp(cached,actual))return EPROTO;
    const char *again=SDL_getenv_unsafe(name);
    return again&&!strcmp(again,actual)?0:EPROTO;
}
int AliSDL_SetProcessEnvironment(const char *name,const char *value){
    if(!valid(name)||!value)return EINVAL;
    if(setenv(name,value,1))return errno?errno:EIO;
    return AliSDL_SyncProcessEnvironment(name);
}
