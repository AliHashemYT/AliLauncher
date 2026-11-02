/* Real consumed HotSpot function bodies, host OS seam. No VM/JNI success faked. */
#include <cstdio>
#include <cstdlib>
#include <cstdarg>
#include <cstring>
#include <cstdint>
#include <string>
#include <vector>
#include <sys/stat.h>
#include <fcntl.h>
#include <io.h>
#undef assert
#define assert(c,...) do{if(!(c)){fprintf(stderr,"FAILED line%d %s\n",__LINE__,#c);exit(1);}}while(0)
using u1=unsigned char;
static unsigned zip_calls,opens,closes;
static bool short_read;
static std::vector<void*> allocations;
struct JavaThread{};
struct ResourceMark{explicit ResourceMark(JavaThread*){}};
static bool UsePerfData=false;
static void* resource(size_t n){auto p=malloc(n?n:1);assert(p);allocations.push_back(p);return p;}
#define NEW_RESOURCE_ARRAY_IN_THREAD(t,k,n) ((k*)resource(n*sizeof(k)))
#define NEW_RESOURCE_ARRAY(k,n) ((k*)resource(n*sizeof(k)))
#define FREE_RESOURCE_ARRAY(k,p,n) ((void)0)
static int jio_snprintf(char* p,size_t n,const char* f,...){va_list a;va_start(a,f);int r=vsnprintf(p,n,f,a);va_end(a);return r;}
struct os{
 static const char* file_separator(){return "/";}
 static int stat(const char* p,struct stat* s){return ::stat(p,s);}
 static int open(const char* p,int f,int m){++opens;return _open(p,f|_O_BINARY,m);}
 static size_t read(int fd,char* p,size_t n){return _read(fd,p,(unsigned)(short_read&&n?n-1:n));}
 static int close(int fd){++closes;return _close(fd);}
};
struct ClassFileStream{enum{verify=1};u1* bytes;size_t size;ClassFileStream(u1*b,size_t n,const char*,int):bytes(b),size(n){}};
struct ClassPathEntry{virtual ~ClassPathEntry()=default;};
struct ClassPathDirEntry:ClassPathEntry{const char* _dir;explicit ClassPathDirEntry(const char*p):_dir(p){}ClassFileStream* open_stream(JavaThread*,const char*);};
using jzfile=void;
struct ClassPathZipEntry:ClassPathEntry{ClassPathZipEntry(jzfile*,const char*,bool,bool){}};
struct Counter{void inc(size_t){}};
struct ClassLoader{
 static Counter* perf_sys_classfile_bytes_read(){static Counter c;return &c;}
 static const char* get_canonical_path(const char*p,JavaThread*){return p;}
 static jzfile* open_zip_file(const char*,char**,JavaThread*){++zip_calls;throw 178;}
 static ClassPathEntry* create_class_path_entry(JavaThread*,const char*,const struct stat*,bool,bool);
};
struct Logger{void operator()(const char*,...)const{}};
#define log_info(...) Logger()
#include "actual_bootstrap_directory.inc"
static void cleanup(){for(void*p:allocations)free(p);allocations.clear();}
int main(int argc,char**argv){
 assert(argc>=3);JavaThread thread;struct stat st{};assert(os::stat(argv[1],&st)==0);assert((st.st_mode&S_IFMT)==S_IFDIR);
 // Regression: a regular patch JAR reaches unavailable raw-ZIP loading.
 struct stat file=st;file.st_mode=S_IFREG;
 try{ClassLoader::create_class_path_entry(&thread,"old.jar",&file,false,false);assert(false);}catch(int n){assert(n==178);}
 assert(zip_calls==1);zip_calls=0;
 auto entry=ClassLoader::create_class_path_entry(&thread,argv[1],&st,false,false);auto dir=dynamic_cast<ClassPathDirEntry*>(entry);assert(dir&&zip_calls==0);
 unsigned checked=0;
 for(int i=2;i<argc;i++){
  auto stream=dir->open_stream(&thread,argv[i]);assert(stream&&stream->size>8);assert(!memcmp(stream->bytes,"\xca\xfe\xba\xbe",4));
  std::string path=std::string(argv[1])+"/"+argv[i];FILE*f=fopen(path.c_str(),"rb");assert(f);std::vector<u1> expected(stream->size);assert(fread(expected.data(),1,expected.size(),f)==expected.size());fclose(f);assert(!memcmp(expected.data(),stream->bytes,expected.size()));delete stream;cleanup();checked++;
 }
 assert(!dir->open_stream(&thread,"java/lang/Missing.class"));cleanup();short_read=true;assert(!dir->open_stream(&thread,argv[2]));cleanup();assert(opens==closes&&zip_calls==0);delete dir;
 printf("BOOTSTRAP_DIRECTORY_PASS classes=%u missing_and_short_read_rejected old_JAR_reproduced zip_calls=%u\n",checked,zip_calls);return 0;
}
