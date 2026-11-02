#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdarg.h>
#include <errno.h>
extern int __wrap_open(const char*,int,...),__wrap_close(int);
extern ssize_t __wrap_read(int,void*,size_t),__wrap_write(int,const void*,size_t),__wrap_pread(int,void*,size_t,off_t),__wrap_pwrite(int,const void*,size_t,off_t);
extern void ps4java_io_json(FILE*),ps4java_io_phase(int);
static int checks,last_flags,last_mode,fail;static off_t offset;
static void check(int b,const char* s){++checks;if(!b){fprintf(stderr,"FAIL %s\n",s);exit(1);}}
unsigned long long ps4java_mc_now_us(void){static unsigned long long t;return t+=10;}
int __real_open(const char* p,int flags,...){check(p!=NULL,"path forwarded");last_flags=flags;if(flags&O_CREAT){va_list v;va_start(v,flags);last_mode=va_arg(v,int);va_end(v);}errno=67;return 9;}
int __real_close(int fd){check(fd==9,"close fd preserved");errno=68;return 0;}
ssize_t __real_read(int fd,void* p,size_t n){check(fd==9&&n>=3,"read request");if(fail){errno=EIO;return -1;}memcpy(p,"abc",3);errno=69;return 3;}
ssize_t __real_write(int fd,const void* p,size_t n){check(fd==9&&n==3&&!memcmp(p,"xyz",3),"write request unchanged");errno=70;return 3;}
ssize_t __real_pread(int fd,void* p,size_t n,off_t o){offset=o;return __real_read(fd,p,n);}
ssize_t __real_pwrite(int fd,const void* p,size_t n,off_t o){offset=o;return __real_write(fd,p,n);}
int main(void){
 ps4java_io_phase(2);int fd=__wrap_open("/data/profile/game/saves/Demo_World/region/r.0.0.mca",O_CREAT|O_RDWR,0600);check(fd==9&&errno==67&&last_flags==(O_CREAT|O_RDWR)&&last_mode==0600,"open flags/mode/errno");
 char buf[8];check(__wrap_read(fd,buf,8)==3&&!memcmp(buf,"abc",3)&&errno==69,"read result/data/errno");check(__wrap_write(fd,"xyz",3)==3&&errno==70,"write result/errno");
 check(__wrap_pread(fd,buf,8,12345)==3&&offset==12345&&errno==69,"pread offset");check(__wrap_pwrite(fd,"xyz",3,23456)==3&&offset==23456&&errno==70,"pwrite offset");
 fail=1;check(__wrap_read(fd,buf,8)==-1&&errno==EIO,"read error preserved");fail=0;
 FILE* f=tmpfile();check(f!=NULL,"reference temporary file");ps4java_io_json(f);rewind(f);char text[8192]={0};fread(text,1,sizeof(text)-1,f);fclose(f);
 check(strstr(text,"\"phase\":2,\"kind\":1,\"reads\":3,\"readBytes\":6,\"readUs\":30,\"writes\":2,\"writeBytes\":6,\"writeUs\":20,\"errors\":1")!=NULL,"region loading counters correct");
 check(__wrap_close(fd)==0&&errno==68,"close result/errno");ps4java_io_phase(3);__wrap_open("/app0/runtime/lib/modules",O_RDONLY);check(last_flags==O_RDONLY,"read-only open takes no vararg");check(__wrap_read(fd,buf,8)==3,"runtime category read");
 ps4java_io_phase(999);check(__wrap_read(fd,buf,8)==3,"invalid phase leaves valid tracking state");
 printf("IO_REFERENCE_PASS checks=%d\n",checks);return 0;
}
