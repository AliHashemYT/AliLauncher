#include "artwork.h"
#include <algorithm>
#include <vector>
#include <deque>
#include <map>
#include <pthread.h>
#include <sys/stat.h>
#include <stdio.h>
#include <stdlib.h>
// The decoder cannot grow native allocations beyond this per-worker budget,
// including malformed compressed image streams. Failed covers retain a fallback.
struct ArtAllocation{size_t bytes;long double alignment;};
static size_t artAllocated=0;
static void* artMalloc(size_t n){if(n>160U*1024*1024||artAllocated+n>160U*1024*1024)return nullptr;auto*p=(ArtAllocation*)malloc(sizeof(ArtAllocation)+n);if(!p)return nullptr;p->bytes=n;artAllocated+=n;return p+1;}
static void artFree(void*p){if(!p)return;auto*h=((ArtAllocation*)p)-1;artAllocated-=h->bytes;free(h);}
static void* artRealloc(void*p,size_t n){if(!p)return artMalloc(n);auto*h=((ArtAllocation*)p)-1;size_t old=h->bytes;if(n>160U*1024*1024||artAllocated-old+n>160U*1024*1024)return nullptr;auto*q=(ArtAllocation*)realloc(h,sizeof(ArtAllocation)+n);if(!q)return nullptr;q->bytes=n;artAllocated=artAllocated-old+n;return q+1;}
#define STBI_MALLOC(n) artMalloc(n)
#define STBI_FREE(p) artFree(p)
#define STBI_REALLOC(p,n) artRealloc(p,n)
#define STB_IMAGE_STATIC
#define STBI_ONLY_PNG
#define STBI_ONLY_JPEG
#define STBI_NO_HDR
#define STBI_NO_LINEAR
#define STBI_MAX_DIMENSIONS 8192
#define STB_IMAGE_IMPLEMENTATION
#include "stb_image.h"
namespace {
struct Image {int w=0,h=0;std::vector<uint32_t> p;unsigned age=0;};
pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
pthread_cond_t condition=PTHREAD_COND_INITIALIZER;
pthread_t worker;bool started=false,stopping=false;unsigned clockValue=0;
std::map<std::string,Image> images;std::deque<std::string> pending;
void* load(void*) {
 for(;;){pthread_mutex_lock(&mutex);while(pending.empty()&&!stopping)pthread_cond_wait(&condition,&mutex);
  if(stopping){pthread_mutex_unlock(&mutex);return nullptr;}auto path=pending.front();pending.pop_front();pthread_mutex_unlock(&mutex);
  Image result;struct stat st;
  if(!lstat(path.c_str(),&st)&&S_ISREG(st.st_mode)&&!S_ISLNK(st.st_mode)&&st.st_size>0&&st.st_size<=16*1024*1024){
   int w=0,h=0,c=0;if(stbi_info(path.c_str(),&w,&h,&c)&&w>0&&h>0&&w<=8192&&h<=8192&&(uint64_t)w*h<=16777216){
    unsigned char* rgba=stbi_load(path.c_str(),&w,&h,&c,4);
    if(rgba){result.w=std::min(w,384);result.h=std::max(1,h*result.w/w);if(result.h>384){result.h=384;result.w=std::max(1,w*384/h);}result.p.resize(result.w*result.h);
     for(int y=0;y<result.h;y++)for(int x=0;x<result.w;x++){auto q=rgba+4*((y*h/result.h)*w+x*w/result.w);result.p[y*result.w+x]=(uint32_t(q[3])<<24)|(uint32_t(q[0])<<16)|(uint32_t(q[1])<<8)|q[2];}stbi_image_free(rgba);}
   }
  }
  pthread_mutex_lock(&mutex);auto at=images.find(path);if(at!=images.end()){result.age=++clockValue;at->second=std::move(result);}pthread_mutex_unlock(&mutex);
 }
}
}
std::string ali_asset(const char* name){const char* root=getenv("ALILAUNCHER_ASSETS");return std::string(root?root:"/app0/launcher/assets")+"/"+name;}
void ali_art(uint32_t* p,const std::string& path,int x,int y,int w,int h){
 if(path.empty()||w<=0||h<=0)return;pthread_mutex_lock(&mutex);
 if(!started&&!stopping){pthread_attr_t a;int e=pthread_attr_init(&a);if(!e){e=pthread_attr_setstacksize(&a,2*1024*1024);if(!e)e=pthread_create(&worker,&a,load,nullptr);pthread_attr_destroy(&a);}started=!e;}
 auto it=images.find(path);if(it==images.end()&&started&&pending.size()<28){if(images.size()>=28){auto oldest=images.begin();for(auto t=images.begin();t!=images.end();++t)if(t->second.age<oldest->second.age)oldest=t;images.erase(oldest);}Image empty;empty.age=++clockValue;images.emplace(path,std::move(empty));if(pending.size()<28){pending.push_back(path);pthread_cond_signal(&condition);}}
 else if(it!=images.end()&&!it->second.p.empty()){
  auto& a=it->second;a.age=++clockValue;int sw=a.w,sh=a.h,sx=0,sy=0;
  if(sw*h>sh*w){int used=sh*w/h;sx=(sw-used)/2;sw=used;}else{int used=sw*h/w;sy=(sh-used)/2;sh=used;}
  for(int yy=std::max(0,y);yy<std::min(720,y+h);yy++)for(int xx=std::max(0,x);xx<std::min(1280,x+w);xx++){
   uint32_t c=a.p[(sy+(yy-y)*sh/h)*a.w+sx+(xx-x)*sw/w],old=p[yy*1280+xx],alpha=c>>24,v=0xff000000;
   for(int s=0;s<24;s+=8)v|=((((c>>s)&255)*alpha+((old>>s)&255)*(255-alpha))/255)<<s;p[yy*1280+xx]=v;
  }
 }pthread_mutex_unlock(&mutex);
}
void ali_art_stop(){pthread_mutex_lock(&mutex);stopping=true;pthread_cond_signal(&condition);pthread_mutex_unlock(&mutex);if(started)pthread_join(worker,nullptr);images.clear();}
