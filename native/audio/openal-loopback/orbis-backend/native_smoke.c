/* Compile/link harness only. No console or audible result is established. */
#include <AL/al.h>
#include <AL/alc.h>
#include <math.h>
#include <stdint.h>
#include <unistd.h>
int main(void)
{
    ALCdevice *device=alcOpenDevice("PS4 AudioOut (SYSTEM MAIN)");
    if(!device)return 1;
    ALCcontext *context=alcCreateContext(device,NULL);
    if(!context){alcCloseDevice(device);return 2;}
    if(!alcMakeContextCurrent(context)){alcDestroyContext(context);alcCloseDevice(device);return 3;}
    int16_t samples[1536];for(unsigned i=0;i<1536;++i)samples[i]=(int16_t)(sin(6.283185307179586*220*i/48000)*2048);
    ALuint buffer=0,source=0;alGenBuffers(1,&buffer);alGenSources(1,&source);
    alBufferData(buffer,AL_FORMAT_MONO16,samples,sizeof(samples),48000);alSourcei(source,AL_BUFFER,buffer);
    alSourcei(source,AL_LOOPING,AL_TRUE);alSourcePlay(source);int error=alGetError()!=AL_NO_ERROR;
    if(!error)usleep(250000);
    alSourceStop(source);alSourcei(source,AL_BUFFER,0);alDeleteSources(1,&source);alDeleteBuffers(1,&buffer);
    error|=alGetError()!=AL_NO_ERROR;alcMakeContextCurrent(NULL);alcDestroyContext(context);
    error|=alcCloseDevice(device)!=ALC_TRUE;return error?4:0;
}
