/* Project diagnostic adapters. The real pinned OpenAL implementation owns all behavior. */
#define AL_LIBTYPE_STATIC
#include <AL/al.h>
#include <AL/alc.h>
#include <string.h>
#include "audio_calls.h"
extern void ps4java_gpu_trace(const char*,int,int);
static ALCdevice* AL_APIENTRY traced_alcOpenDevice(const ALCchar* name){ps4java_gpu_trace("java-audio-call-alcOpenDevice",0,0);ALCdevice* value=alcOpenDevice(name);ps4java_gpu_trace("java-audio-call-alcOpenDevice",1,0);return value;}
static ALCcontext* AL_APIENTRY traced_alcCreateContext(ALCdevice* d,const ALCint* attrs){ps4java_gpu_trace("java-audio-call-alcCreateContext",0,0);ALCcontext* value=alcCreateContext(d,attrs);ps4java_gpu_trace("java-audio-call-alcCreateContext",1,0);return value;}
static ALCboolean AL_APIENTRY traced_alcMakeContextCurrent(ALCcontext* c){ps4java_gpu_trace("java-audio-call-alcMakeContextCurrent",0,0);ALCboolean value=alcMakeContextCurrent(c);ps4java_gpu_trace("java-audio-call-alcMakeContextCurrent",1,0);return value;}
static ALCcontext* AL_APIENTRY traced_alcGetCurrentContext(void){ps4java_gpu_trace("java-audio-call-alcGetCurrentContext",0,0);ALCcontext* value=alcGetCurrentContext();ps4java_gpu_trace("java-audio-call-alcGetCurrentContext",1,0);return value;}
static void AL_APIENTRY traced_alcDestroyContext(ALCcontext* c){ps4java_gpu_trace("java-audio-call-alcDestroyContext",0,0);alcDestroyContext(c);ps4java_gpu_trace("java-audio-call-alcDestroyContext",1,0);}
static ALCboolean AL_APIENTRY traced_alcCloseDevice(ALCdevice* d){ps4java_gpu_trace("java-audio-call-alcCloseDevice",0,0);ALCboolean value=alcCloseDevice(d);ps4java_gpu_trace("java-audio-call-alcCloseDevice",1,0);return value;}
static void AL_APIENTRY traced_alGenBuffers(ALsizei n,ALuint* b){ps4java_gpu_trace("java-audio-call-alGenBuffers",0,0);alGenBuffers(n,b);ps4java_gpu_trace("java-audio-call-alGenBuffers",1,0);}
static void AL_APIENTRY traced_alBufferData(ALuint b,ALenum f,const ALvoid* d,ALsizei s,ALsizei r){ps4java_gpu_trace("java-audio-call-alBufferData",0,0);alBufferData(b,f,d,s,r);ps4java_gpu_trace("java-audio-call-alBufferData",1,0);}
static void AL_APIENTRY traced_alGenSources(ALsizei n,ALuint* s){ps4java_gpu_trace("java-audio-call-alGenSources",0,0);alGenSources(n,s);ps4java_gpu_trace("java-audio-call-alGenSources",1,0);}
static void AL_APIENTRY traced_alSourcei(ALuint s,ALenum p,ALint v){ps4java_gpu_trace("java-audio-call-alSourcei",0,0);alSourcei(s,p,v);ps4java_gpu_trace("java-audio-call-alSourcei",1,0);}
static void AL_APIENTRY traced_alSourcePlay(ALuint s){ps4java_gpu_trace("java-audio-call-alSourcePlay",0,0);alSourcePlay(s);ps4java_gpu_trace("java-audio-call-alSourcePlay",1,0);}
static void AL_APIENTRY traced_alSourcePause(ALuint s){ps4java_gpu_trace("java-audio-call-alSourcePause",0,0);alSourcePause(s);ps4java_gpu_trace("java-audio-call-alSourcePause",1,0);}
static void AL_APIENTRY traced_alSourceStop(ALuint s){ps4java_gpu_trace("java-audio-call-alSourceStop",0,0);alSourceStop(s);ps4java_gpu_trace("java-audio-call-alSourceStop",1,0);}
static void AL_APIENTRY traced_alDeleteSources(ALsizei n,const ALuint* s){ps4java_gpu_trace("java-audio-call-alDeleteSources",0,0);alDeleteSources(n,s);ps4java_gpu_trace("java-audio-call-alDeleteSources",1,0);}
static void AL_APIENTRY traced_alDeleteBuffers(ALsizei n,const ALuint* b){ps4java_gpu_trace("java-audio-call-alDeleteBuffers",0,0);alDeleteBuffers(n,b);ps4java_gpu_trace("java-audio-call-alDeleteBuffers",1,0);}
static ALboolean AL_APIENTRY traced_alIsSource(ALuint s){ps4java_gpu_trace("java-audio-call-alIsSource",0,0);ALboolean value=alIsSource(s);ps4java_gpu_trace("java-audio-call-alIsSource",1,0);return value;}
static ALboolean AL_APIENTRY traced_alIsBuffer(ALuint b){ps4java_gpu_trace("java-audio-call-alIsBuffer",0,0);ALboolean value=alIsBuffer(b);ps4java_gpu_trace("java-audio-call-alIsBuffer",1,0);return value;}
static void AL_APIENTRY traced_alGetSourcei(ALuint s,ALenum p,ALint* v){ps4java_gpu_trace("java-audio-call-alGetSourcei",0,0);alGetSourcei(s,p,v);ps4java_gpu_trace("java-audio-call-alGetSourcei",1,0);}
static ALenum AL_APIENTRY traced_alGetError(void){ps4java_gpu_trace("java-audio-call-alGetError",0,0);ALenum value=alGetError();ps4java_gpu_trace("java-audio-call-alGetError",1,0);return value;}
static void* AL_APIENTRY traced_alGetProcAddress(const ALchar* name){return ps4java_audio_trace_address(name,alGetProcAddress(name));}
void *ps4java_audio_trace_address(const char* name,void* real){
    if(!real)return real;
    if(!strcmp(name,"alGetProcAddress"))return (void*)&traced_alGetProcAddress;
    if(!strcmp(name,"alcOpenDevice"))return (void*)&traced_alcOpenDevice;
    if(!strcmp(name,"alcCreateContext"))return (void*)&traced_alcCreateContext;
    if(!strcmp(name,"alcMakeContextCurrent"))return (void*)&traced_alcMakeContextCurrent;
    if(!strcmp(name,"alcGetCurrentContext"))return (void*)&traced_alcGetCurrentContext;
    if(!strcmp(name,"alcDestroyContext"))return (void*)&traced_alcDestroyContext;
    if(!strcmp(name,"alcCloseDevice"))return (void*)&traced_alcCloseDevice;
    if(!strcmp(name,"alGenBuffers"))return (void*)&traced_alGenBuffers;
    if(!strcmp(name,"alBufferData"))return (void*)&traced_alBufferData;
    if(!strcmp(name,"alGenSources"))return (void*)&traced_alGenSources;
    if(!strcmp(name,"alSourcei"))return (void*)&traced_alSourcei;
    if(!strcmp(name,"alSourcePlay"))return (void*)&traced_alSourcePlay;
    if(!strcmp(name,"alSourcePause"))return (void*)&traced_alSourcePause;
    if(!strcmp(name,"alSourceStop"))return (void*)&traced_alSourceStop;
    if(!strcmp(name,"alDeleteSources"))return (void*)&traced_alDeleteSources;
    if(!strcmp(name,"alDeleteBuffers"))return (void*)&traced_alDeleteBuffers;
    if(!strcmp(name,"alIsSource"))return (void*)&traced_alIsSource;
    if(!strcmp(name,"alIsBuffer"))return (void*)&traced_alIsBuffer;
    if(!strcmp(name,"alGetSourcei"))return (void*)&traced_alGetSourcei;
    if(!strcmp(name,"alGetError"))return (void*)&traced_alGetError;
    return real;
}
