"""Repair only SDL_CreateMutex's confirmed undersized native attribute local."""
from common import *
import importlib.util
spec=importlib.util.spec_from_file_location('sdl_mutex_extract',ROOT/'native/openjdk/prepare-source.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
def prepare(text):
    old=h.extract_function(text,'SDL_Mutex *SDL_CreateMutex(void)')
    new='''SDL_Mutex *SDL_CreateMutex(void)
{
    SDL_Mutex *mutex = (SDL_Mutex *)SDL_calloc(1, sizeof(*mutex));
    if (mutex) {
        const int code = ali_sdl_recursive_mutex_init(&mutex->id);
        if (code) {
            SDL_SetError("Orbis SDL recursive mutex initialization failed: %d", code);
            SDL_free(mutex);
            mutex = NULL;
        }
    }
    return mutex;
}'''
    text=text.replace(old,new,1)
    anchor='#include "SDL_sysmutex_c.h"';assert text.count(anchor)==1
    return text.replace(anchor,anchor+'\n/* AliLauncher altered: native pointer attribute ABI, canary guarded. */\n#include "SDL_orbismutexattr.h"',1)
