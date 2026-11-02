/* Project-owned PC reference for real OpenAL Soft. No AudioOut or console pass. */
#include <AL/al.h>
#include <AL/alc.h>
#include <AL/alext.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

enum { BLOCK = 256, RATE = 48000 };
static unsigned checks, contexts, sources, buffers, rendered;
#define CHECK(condition) do { ++checks; if (!(condition)) { \
  fprintf(stderr,"OpenAL check failed at line %d: %s\n",__LINE__,#condition); return 1; } } while (0)
typedef struct { uint64_t before; int16_t samples[BLOCK*2]; uint64_t after; } OwnedBlock;
static int render(ALCdevice* device, OwnedBlock* block) {
  block->before = UINT64_C(0x5b3d9014a723619f);
  block->after = UINT64_C(0x88e30ac510479b21);
  memset(block->samples,0xa5,sizeof(block->samples));
  alcRenderSamplesSOFT(device,block->samples,BLOCK); rendered += BLOCK;
  return block->before == UINT64_C(0x5b3d9014a723619f) &&
    block->after == UINT64_C(0x88e30ac510479b21) && alcGetError(device)==ALC_NO_ERROR;
}
static ALCcontext* create(ALCdevice* device) {
  const ALCint attributes[] = {ALC_FREQUENCY,RATE,ALC_FORMAT_CHANNELS_SOFT,ALC_STEREO_SOFT,
    ALC_FORMAT_TYPE_SOFT,ALC_SHORT_SOFT,ALC_HRTF_SOFT,ALC_FALSE,0};
  ALCcontext* context=alcCreateContext(device,attributes);
  if(context) ++contexts;
  return context;
}
int main(void) {
  CHECK(alcIsExtensionPresent(NULL,"ALC_SOFT_loopback"));
  ALCdevice* device=alcLoopbackOpenDeviceSOFT(NULL); CHECK(device!=NULL);
  CHECK(alcIsRenderFormatSupportedSOFT(device,RATE,ALC_STEREO_SOFT,ALC_SHORT_SOFT));
  CHECK(!alcIsRenderFormatSupportedSOFT(device,RATE,0x7ffffff,ALC_SHORT_SOFT));
  CHECK(alcGetError(device)==ALC_NO_ERROR);
  CHECK(!alcIsRenderFormatSupportedSOFT(device,0,ALC_STEREO_SOFT,ALC_SHORT_SOFT));
  CHECK(alcGetError(device)==ALC_INVALID_VALUE);
  ALCcontext* context=create(device); CHECK(context!=NULL); CHECK(alcMakeContextCurrent(context));
  OwnedBlock block; CHECK(render(device,&block));
  for(int i=0;i<BLOCK*2;++i) CHECK(abs((int)block.samples[i])<=2);
  ALuint buffer,source; alGenBuffers(1,&buffer); ++buffers; CHECK(alGetError()==AL_NO_ERROR);
  alGenSources(1,&source); ++sources; CHECK(alGetError()==AL_NO_ERROR);
  int16_t tone[RATE/4];
  for(unsigned i=0;i<RATE/4;++i)tone[i]=(int16_t)(6000.0*sin(2.0*3.141592653589793*440.0*i/RATE));
  alBufferData(buffer,AL_FORMAT_MONO16,tone,sizeof(tone),RATE); CHECK(alGetError()==AL_NO_ERROR);
  alSourcei(source,AL_BUFFER,buffer); alSourcePlay(source); CHECK(alGetError()==AL_NO_ERROR);
  uint64_t energy=0; int peak=0,nonzero=0;
  for(int b=0;b<16;++b){ CHECK(render(device,&block));
    for(int i=0;i<BLOCK*2;++i){int s=block.samples[i]; if(abs(s)>peak)peak=abs(s); energy+=(int64_t)s*s; if(abs(s)>128)++nonzero;}
  }
  CHECK(energy>UINT64_C(100000000)); CHECK(nonzero>1024); CHECK(peak>1000 && peak<12000);
  alSourcePause(source); CHECK(alGetError()==AL_NO_ERROR); ALint state=0;
  alGetSourcei(source,AL_SOURCE_STATE,&state); CHECK(state==AL_PAUSED);
  for(int b=0;b<4;++b)CHECK(render(device,&block));
  for(int i=0;i<BLOCK*2;++i)CHECK(abs((int)block.samples[i])<=2);
  alSourcePlay(source); CHECK(alGetError()==AL_NO_ERROR); CHECK(render(device,&block));
  alSourceStop(source); CHECK(alGetError()==AL_NO_ERROR);
  alSourcei(source,AL_BUFFER,0); alDeleteSources(1,&source); --sources;
  alDeleteBuffers(1,&buffer); --buffers; CHECK(alGetError()==AL_NO_ERROR);
  alGenBuffers(1,&buffer); ++buffers;
  alBufferData(buffer,0x7ffffff,tone,sizeof(tone),RATE); CHECK(alGetError()==AL_INVALID_ENUM);
  alBufferData(buffer,AL_FORMAT_MONO16,tone,-1,RATE); CHECK(alGetError()==AL_INVALID_VALUE);
  alDeleteBuffers(1,&buffer); --buffers; CHECK(alGetError()==AL_NO_ERROR);
  CHECK(alcMakeContextCurrent(NULL)); alcDestroyContext(context); --contexts;
  /* Repeated contexts exercise the actual library's resource teardown. */
  for(int attempt=0;attempt<24;++attempt){
    context=create(device); CHECK(context!=NULL); CHECK(alcMakeContextCurrent(context));
    CHECK(render(device,&block)); CHECK(alcMakeContextCurrent(NULL));
    alcDestroyContext(context); --contexts; CHECK(alcGetError(device)==ALC_NO_ERROR);
  }
  CHECK(contexts==0 && sources==0 && buffers==0); CHECK(alcCloseDevice(device));
  printf("{\"status\":\"passed_real_openal_loopback\",\"checks\":%u,\"renderedFrames\":%u,"
    "\"sampleRate\":48000,\"channels\":2,\"bits\":16,\"blockFrames\":256,"
    "\"peak\":%d,\"liveContexts\":%u,\"liveSources\":%u,\"liveBuffers\":%u,"
    "\"consoleTested\":false,\"audioOutSubmitted\":false,\"javaOpenALVerified\":false}\n",
    checks,rendered,peak,contexts,sources,buffers);
  return 0;
}

