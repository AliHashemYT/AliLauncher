/* PC check: the copy equals memcpy for every length and alignment, and never writes past the end. */
#include "orbis_stream_copy.h"
#include <stdio.h>
#include <stdlib.h>
static _Alignas(64) uint32_t a[70000], b[70000];
int main(void){
  unsigned cases=0; for(unsigned i=0;i<70000;i++)a[i]=i*2654435761u+7;
  for(unsigned off=0;off<32;off++)for(unsigned n=0;n<300;n++){
    memset(b,0xEE,sizeof(uint32_t)*(n+8)); orbis_stream_copy(b,a+off,n);
    if(memcmp(b,a+off,n*4)||b[n]!=0xEEEEEEEEu||b[n+1]!=0xEEEEEEEEu){printf("FAIL %u %u\n",off,n);return 1;} cases++; }
  for(unsigned off=0;off<20;off++){orbis_stream_copy(b,a+off,65536);if(memcmp(b,a+off,65536*4))return 2;cases++;}
  printf("STREAM_COPY_OK %u cases\n",cases);return 0;}
