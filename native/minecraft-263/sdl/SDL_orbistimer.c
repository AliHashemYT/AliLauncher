/* AliLauncher by AliHashemYT: Orbis clock ABI, not Linux clock-id constants. */
#include "SDL_internal.h"
#include "timer/SDL_timer_c.h"
#include <orbis/libkernel.h>
Uint64 SDL_GetPerformanceCounter(void){return sceKernelGetProcessTimeCounter();}
Uint64 SDL_GetPerformanceFrequency(void){return sceKernelGetProcessTimeCounterFrequency();}
void SDL_SYS_DelayNS(Uint64 ns){
    // Sleep in bounded chunks; never truncate a large duration to32 bits.
    Uint64 us=ns/1000+(ns%1000!=0);
    while(us){Uint32 part=us>1000000?1000000:(Uint32)us;sceKernelUsleep(part);us-=part;}
}
