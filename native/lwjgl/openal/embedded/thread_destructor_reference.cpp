// Real pthread teardown executes the production compatibility callback list.
// Key/allocation/set failures are supplied; no PS4 code or audio is executed.
#include <pthread.h>
#include <atomic>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <thread>
#include <vector>
extern "C" int reference_thread_atexit(void(*)(void*),void*,void*);
enum Failure {None,Key,Allocation,SetSpecific};
static Failure failure;
static std::atomic<unsigned> checks{},keys{},allocations{},frees{},getCalls{},setCalls{},callbacks{},bad{},live{};
static void check(bool value,const char *stage){++checks;if(!value){fprintf(stderr,"THREAD_DTOR_REFERENCE_FAIL %s\n",stage);abort();}}
extern "C" int reference_key_create(pthread_key_t *key,void(*callback)(void*)) {++keys;return failure==Key?EAGAIN:pthread_key_create(key,callback);}
extern "C" void *reference_malloc(size_t bytes) {++allocations;if(failure==Allocation)return nullptr;void *p=malloc(bytes);if(p)++live;return p;}
extern "C" void reference_free(void *p) {if(p){++frees;--live;}free(p);}
extern "C" void *reference_getspecific(pthread_key_t key) {++getCalls;return pthread_getspecific(key);}
extern "C" int reference_setspecific(pthread_key_t key,const void *value) {++setCalls;return failure==SetSpecific?EAGAIN:pthread_setspecific(key,value);}
struct Row {std::thread::id owner;unsigned count{},order[3]{};};
struct Entry {Row *row;unsigned number;};
static void destroy(void *pointer){auto *entry=static_cast<Entry*>(pointer);Row &row=*entry->row;
    if(row.owner!=std::this_thread::get_id() || row.count>=3){++bad;return;}
    row.order[row.count++]=entry->number;++callbacks;
}
int main(int argc,char **argv)
{
    check(argc==2,"explicit case");
    if(!strcmp(argv[1],"key-failure"))failure=Key;
    else if(!strcmp(argv[1],"allocation-failure"))failure=Allocation;
    else if(!strcmp(argv[1],"set-failure"))failure=SetSpecific;
    else check(!strcmp(argv[1],"normal"),"known case");
    const unsigned workers=failure==None?4:1;Row rows[4];Entry entries[4][3];std::vector<std::thread> threads;
    for(unsigned t{0};t<workers;++t){for(unsigned i{0};i<3;++i)entries[t][i]={&rows[t],i+1};
        threads.emplace_back([&,t]{rows[t].owner=std::this_thread::get_id();
            if(failure==None){for(unsigned i{0};i<3;++i)check(reference_thread_atexit(destroy,&entries[t][i],nullptr)==0,"real callback registration");}
            else {check(reference_thread_atexit(destroy,&entries[t][0],nullptr)==-1,"supplied failure rejected");if(failure==Key)check(reference_thread_atexit(destroy,&entries[t][1],nullptr)==-1,"failed key remains rejected without misuse");}
        });
    }
    for(auto &thread:threads)thread.join();
    check(!bad.load() && !live.load(),"no wrong-owner callback or retained allocation");
    if(failure==None){check(keys==1 && callbacks==12 && allocations==12 && frees==12,"one real key and twelve executed/released registrations");for(unsigned t{0};t<4;++t)check(rows[t].count==3 && rows[t].order[0]==3 && rows[t].order[1]==2 && rows[t].order[2]==1,"LIFO teardown on each real worker");}
    else {check(!callbacks.load(),"failed registration runs no callback");
        if(failure==Key)check(keys==1 && !allocations.load() && !getCalls.load() && !setCalls.load(),"failed key never allocates or accesses an unowned key");
        else if(failure==Allocation)check(keys==1 && allocations==1 && !frees.load() && !getCalls.load() && !setCalls.load(),"failed allocation creates no owned list entry");
        else check(keys==1 && allocations==1 && frees==1 && getCalls==1 && setCalls==1,"failed arming releases the acquired entry");
    }
    printf("THREAD_DTOR_REFERENCE_PASS case=%s checks=%u callbacks=%u live=%u\n",argv[1],checks.load(),callbacks.load(),live.load());
}
