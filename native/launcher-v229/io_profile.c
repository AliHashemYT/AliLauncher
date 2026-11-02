/* Passive native file-I/O counters. Saving semantics, flags, results and errno are unchanged. */
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdarg.h>
#include <errno.h>
extern unsigned long long ps4java_mc_now_us(void);
static _Atomic unsigned phase,fd_kind[4096];
struct counts{_Atomic uint64_t reads,read_bytes,read_us,writes,write_bytes,write_us,errors;};
static struct counts stats[4][4];static _Atomic uint64_t overflow;
/* phase: startup/title/loading/world. kind: unclassified/region/other_save/runtime. */
void ps4java_io_phase(int value){if(value>=0&&value<4)atomic_store(&phase,value);}
static unsigned category(const char* p){if(!p)return 0;if(strstr(p,"/saves/"))return strstr(p,".mca")?1:2;if(strstr(p,"/runtime/")||strstr(p,"/assets/"))return 3;return 0;}
extern int __real_open(const char*,int,...);extern int __real_close(int);
extern int orbiscraft_open_checked(const char*,int,int);
int __wrap_open(const char* path,int flags,...){int mode=0;if(flags&O_CREAT){va_list v;va_start(v,flags);mode=va_arg(v,int);va_end(v);}int result=orbiscraft_open_checked(path,flags,mode);int saved=errno;if(result>=0){if(result<4096)atomic_store(&fd_kind[result],category(path));else atomic_fetch_add(&overflow,1);}errno=saved;return result;}
int __wrap_close(int fd){int result=__real_close(fd),saved=errno;if(!result&&fd>=0&&fd<4096)atomic_store(&fd_kind[fd],0);errno=saved;return result;}
static void record(int fd,int write,ssize_t n,uint64_t started,int p){unsigned k=fd>=0&&fd<4096?atomic_load(&fd_kind[fd]):0;struct counts* s=&stats[p][k];uint64_t us=ps4java_mc_now_us()-started;if(write){atomic_fetch_add(&s->writes,1);atomic_fetch_add(&s->write_us,us);if(n>0)atomic_fetch_add(&s->write_bytes,n);}else{atomic_fetch_add(&s->reads,1);atomic_fetch_add(&s->read_us,us);if(n>0)atomic_fetch_add(&s->read_bytes,n);}if(n<0)atomic_fetch_add(&s->errors,1);}
extern ssize_t __real_read(int,void*,size_t);extern ssize_t __real_write(int,const void*,size_t);extern ssize_t __real_pread(int,void*,size_t,off_t);extern ssize_t __real_pwrite(int,const void*,size_t,off_t);
#define IO(name,args,call,w) ssize_t __wrap_##name args{unsigned p=atomic_load(&phase);uint64_t start=ps4java_mc_now_us();ssize_t result=__real_##name call;int saved=errno;record(fd,w,result,start,p);errno=saved;return result;}
IO(read,(int fd,void* b,size_t n),(fd,b,n),0)
IO(write,(int fd,const void* b,size_t n),(fd,b,n),1)
IO(pread,(int fd,void* b,size_t n,off_t o),(fd,b,n,o),0)
IO(pwrite,(int fd,const void* b,size_t n,off_t o),(fd,b,n,o),1)
void ps4java_io_json(FILE* f){fprintf(f,",\"fileIo\":{\"scope\":\"wrapped_libc_calls_overlapping_wall_time_not_all_kernel_IO;_dup_or_mapped_IO_unclassified\",\"phase\":%u,\"fdTrackingOverflow\":%llu,\"rows\":[",atomic_load(&phase),(unsigned long long)atomic_load(&overflow));for(unsigned p=0;p<4;p++)for(unsigned k=0;k<4;k++){struct counts* s=&stats[p][k];fprintf(f,"%s{\"phase\":%u,\"kind\":%u,\"reads\":%llu,\"readBytes\":%llu,\"readUs\":%llu,\"writes\":%llu,\"writeBytes\":%llu,\"writeUs\":%llu,\"errors\":%llu}",p||k?",":"",p,k,(unsigned long long)atomic_load(&s->reads),(unsigned long long)atomic_load(&s->read_bytes),(unsigned long long)atomic_load(&s->read_us),(unsigned long long)atomic_load(&s->writes),(unsigned long long)atomic_load(&s->write_bytes),(unsigned long long)atomic_load(&s->write_us),(unsigned long long)atomic_load(&s->errors));}fputs("]}",f);}
