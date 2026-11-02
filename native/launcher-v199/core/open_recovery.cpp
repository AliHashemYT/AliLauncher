#include "orbis_fs.h"
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#ifdef ORBIS_OPEN_REFERENCE
extern "C" int test_legacy_open(const char*,int,int);
#else
extern "C" int __real_open(const char*,int,...);
static_assert(O_RDONLY==0 && O_CREAT==0x200 && O_CLOEXEC==0x100000,"Checked BSD flags");
#endif
extern "C" void orbiscraft_file_open_recovery(int,int,int);
// FileInputStream/FileOutputStream compile through the existing __wrap_open. Keep the
// existing path/flag handling. On EMFILE only, try the already checked kernel
// backend once, to distinguish the POSIX entry point from a real kernel limit.
// A real kernel failure remains a failure. No limit is raised or file closed.
extern "C" int orbiscraft_open_checked(const char*path,int flags,int mode){
#ifdef ORBIS_OPEN_REFERENCE
 int result=test_legacy_open(path,flags,mode);
#else
 int result=__real_open(path,flags,mode);
#endif
 if(result>=0 || errno!=EMFILE || !path || path[0]!='/')return result;
 const int primary=errno;int fd=-1;int code=ps4jvm_fs_open(path,flags,mode,&fd);
 orbiscraft_file_open_recovery(primary,code,flags);
 if(code){errno=code;return -1;}errno=primary;return fd;
}
