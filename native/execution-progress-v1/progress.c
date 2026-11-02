#include "progress.h"
#include <stdatomic.h>
#include <stddef.h>
#include <string.h>
#include <errno.h>
#define CAPACITY 256
#define TEXT 96
typedef struct {
  _Atomic unsigned ready,sequence;
  uintptr_t owner;uint32_t tid;
  char name[TEXT];
  _Atomic unsigned char klass[TEXT],method[TEXT];
  _Atomic int bci;
  _Atomic uint64_t batches;
} Row;
static Row records[CAPACITY];
static _Atomic unsigned count,overflow;
static _Thread_local Row* own;
static void plain(char* to,const char* from){
  unsigned i=0;if(from)for(;i<TEXT-1&&from[i];++i){unsigned c=(unsigned char)from[i];to[i]=(c>=32&&c<=126&&c!='"'&&c!='\\')?(char)c:'_';}to[i]=0;
}
static void copy(_Atomic unsigned char* to,const unsigned char* from,int size){
  unsigned n=from&&size>0?((unsigned)size<TEXT-1?(unsigned)size:TEXT-1):0;
  for(unsigned i=0;i<n;++i){unsigned c=from[i];atomic_store_explicit(to+i,(unsigned char)((c>=32&&c<=126&&c!='"'&&c!='\\')?c:'_'),memory_order_relaxed);}
  atomic_store_explicit(to+n,0,memory_order_relaxed);
}
void ps4java_exec_progress_register(uintptr_t owner,uint32_t tid,const char* name){
  int saved=errno;if(!owner||!tid){errno=saved;return;}
  if(own&&own->owner==owner&&own->tid==tid){errno=saved;return;}
  unsigned i=atomic_fetch_add_explicit(&count,1,memory_order_relaxed);
  if(i>=CAPACITY){atomic_fetch_add_explicit(&overflow,1,memory_order_relaxed);own=NULL;errno=saved;return;}
  Row* r=records+i;r->owner=owner;r->tid=tid;plain(r->name,name);
  atomic_store_explicit(&r->ready,1,memory_order_release);own=r;errno=saved;
}
void ps4java_exec_progress_tick(const unsigned char* klass,int ks,const unsigned char* method,int ms,int bci){
  int saved=errno;Row* r=own;if(!r){errno=saved;return;}
  atomic_fetch_add_explicit(&r->sequence,1,memory_order_seq_cst);
  copy(r->klass,klass,ks);copy(r->method,method,ms);atomic_store_explicit(&r->bci,bci,memory_order_relaxed);
  atomic_fetch_add_explicit(&r->batches,1,memory_order_relaxed);
  atomic_fetch_add_explicit(&r->sequence,1,memory_order_seq_cst);errno=saved;
}
static void snapshot(char* to,_Atomic unsigned char* from){
  for(unsigned i=0;i<TEXT;++i){to[i]=(char)atomic_load_explicit(from+i,memory_order_relaxed);if(!to[i])return;}to[TEXT-1]=0;
}
void ps4java_exec_progress_json(FILE* f){
  int saved=errno;unsigned n=atomic_load_explicit(&count,memory_order_relaxed);if(n>CAPACITY)n=CAPACITY;
  fprintf(f,",\"executionProgress\":{\"source\":\"own_thread_Zero_backward_branch_batches\",\"branchesPerBatch\":4096,\"capacity\":256,\"registrationOverflow\":%u,\"chunkCompletionInferred\":false,\"rows\":[",atomic_load_explicit(&overflow,memory_order_relaxed));
  unsigned emitted=0;
  for(unsigned i=0;i<n;++i){
    Row* r=records+i;if(!atomic_load_explicit(&r->ready,memory_order_acquire))continue;
    unsigned before=atomic_load_explicit(&r->sequence,memory_order_seq_cst);
    if(emitted++)fputc(',',f);
    fprintf(f,"{\"registration\":%u,\"tid\":%u,\"name\":\"%s\"",i,r->tid,r->name);
    char klass[TEXT],method[TEXT];snapshot(klass,r->klass);snapshot(method,r->method);
    int bci=atomic_load_explicit(&r->bci,memory_order_relaxed);uint64_t batches=atomic_load_explicit(&r->batches,memory_order_relaxed);
    unsigned after=atomic_load_explicit(&r->sequence,memory_order_seq_cst);
    if((before&1)||before!=after)fputs(",\"sampleBusy\":true}",f);
    else fprintf(f,",\"sampleBusy\":false,\"backwardBranchBatches\":%llu,\"lastClass\":\"%s\",\"lastMethod\":\"%s\",\"lastBci\":%d}",(unsigned long long)batches,klass,method,bci);
  }
  fputs("]}",f);errno=saved;
}
