// AliLauncher by AliHashemYT. PC SaveData provider fixture; NOT encryption.
#pragma once
#include <stdint.h>
#include <io.h>
#define NOMINMAX
#include <windows.h>
#include <errno.h>
// PC CRT adaptation: use POSIX-equivalent replacement for this fixture only.
inline int ali_storage_host_rename(const char*a,const char*b){
 if(MoveFileExA(a,b,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))return 0;
 errno=EIO;return -1;
}
#define rename ali_storage_host_rename
#define fsync _commit
struct OrbisSaveDataMountPoint{char data[16];};
struct OrbisSaveDataDirName{char data[32];};
struct OrbisSaveDataMount2{int32_t userId;OrbisSaveDataDirName*dirName;uint64_t blocks;uint32_t mountMode;};
struct OrbisSaveDataMountResult{char mountPathName[16];};
enum{ORBIS_SYSMODULE_INTERNAL_SAVE_DATA=1,ORBIS_SAVE_DATA_BLOCKS_MIN2=96,ORBIS_SAVE_DATA_MOUNT_MODE_RDWR=2,ORBIS_SAVE_DATA_MOUNT_MODE_CREATE2=4,ORBIS_SAVE_DATA_MOUNT_MODE_CREATE=8};
int sceSysmoduleLoadModuleInternal(int);
int sceSaveDataInitialize3(int);
int sceUserServiceGetInitialUser(int32_t*);
int sceSaveDataMount2(OrbisSaveDataMount2*,OrbisSaveDataMountResult*);
int sceSaveDataUmount(OrbisSaveDataMountPoint*);
const char*ali_storage_host_root();
#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif
