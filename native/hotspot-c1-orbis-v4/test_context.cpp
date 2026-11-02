#include "context.hpp"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(){
  alignas(8) uint64_t words[40];for(unsigned i=0;i<40;++i)words[i]=0x10000+i;
  words[29]=0x43;words[32]=0x3b;words[33]=1152;
  uint64_t saved[40];memcpy(saved,words,sizeof words);unsigned checks=0;
  assert(ps4java_c1_context_valid(words));++checks;
  for(unsigned i=8;i<34;++i){assert(ps4java_c1_context_get(words,i)==words[i]);++checks;}
  assert(ps4java_c1_context_set_pc(words,0x25000));++checks;
  for(unsigned i=0;i<40;++i){assert(words[i]==(i==28?0x25000:saved[i]));++checks;}
  for(unsigned i: {17u,28u,29u,31u,32u,33u}){
    memcpy(words,saved,sizeof words);words[i]=1;
    assert(!ps4java_c1_context_valid(words));++checks;
    assert(ps4java_c1_context_get(words,28)==0);++checks;
    uint64_t rejected[40];memcpy(rejected,words,sizeof words);
    assert(!ps4java_c1_context_set_pc(words,0x35000));++checks;
    assert(!memcmp(rejected,words,sizeof words));++checks;
  }
  memcpy(words,saved,sizeof words);
  assert(!ps4java_c1_context_set_pc(words,0));++checks;
  assert(!memcmp(saved,words,sizeof words));++checks;
  assert(!ps4java_c1_context_valid(nullptr));++checks;
  assert(!ps4java_c1_context_valid((char*)words+1));++checks;
  assert(ps4java_c1_context_get(words,34)==0);++checks;
  printf("C1_CONTEXT_CHECKS %u\n",checks);
}
