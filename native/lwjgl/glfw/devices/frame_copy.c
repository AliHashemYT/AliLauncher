#include "device_hooks.h"
#include <errno.h>
int ps4java_glfw_blit_rgba(const uint8_t* src,size_t bytes,int w,int h,
                         uint32_t* dst,size_t capacity,int dw,int dh,int pitch) {
    if(!src || !dst || w<1 || h<1 || dw<1 || dh<1 || pitch<dw ||
       w>1920 || h>1080 || dw>1920 || dh>1080 || pitch>8192)return EINVAL;
    if(bytes!=(size_t)w*(size_t)h*4 || capacity<(size_t)pitch*(size_t)dh)return EINVAL;
    uintptr_t begin=(uintptr_t)src,end=begin+bytes,dbegin=(uintptr_t)dst;
    size_t written=(size_t)pitch*(size_t)dh*sizeof(uint32_t);
    uintptr_t dend=dbegin+written;
    if(end<begin || dend<dbegin || (begin<dend && dbegin<end))return EINVAL;
    for(int y=0;y<dh;++y) {
        int sy=h-1-(int)((size_t)y*(size_t)h/(size_t)dh);
        for(int x=0;x<dw;++x) {
            int sx=(int)((size_t)x*(size_t)w/(size_t)dw);
            const uint8_t* p=src+((size_t)sy*(size_t)w+(size_t)sx)*4;
            dst[(size_t)y*(size_t)pitch+(size_t)x]=
                ((uint32_t)p[3]<<24)|((uint32_t)p[0]<<16)|((uint32_t)p[1]<<8)|p[2];
        }
    }
    return 0;
}
