// AliLauncher — created and maintained by AliHashemYT.
// Called only after the existing 26.3 instance transaction validates the path.
#pragma once
#include <sys/stat.h>
#if !defined(LC_DIRENT_REFERENCE)
#include <dirent.h>
#endif
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <string>
#include <unistd.h>
#include "nofollow.h"
static int ali247_startup_paths(const char* directory){
    if(!directory||!directory[0]||strlen(directory)>511)return EINVAL;
    struct stat st={};if(lstat(directory,&st))return errno>0?errno:EIO;
    if(S_ISLNK(st.st_mode))return ELOOP;if(!S_ISDIR(st.st_mode))return ENOTDIR;
    char path[640];int n=snprintf(path,sizeof(path),"%s/logs",directory);
    if(n<0||size_t(n)>=sizeof(path))return ENAMETOOLONG;
    if(mkdir(path,0700)&&errno!=EEXIST)return errno>0?errno:EIO;
    if(lstat(path,&st))return errno>0?errno:EIO;
    if(S_ISLNK(st.st_mode))return ELOOP;if(!S_ISDIR(st.st_mode))return ENOTDIR;
    if(chdir(directory))return errno>0?errno:EIO;
    char actual[640];if(!getcwd(actual,sizeof(actual)))return errno>0?errno:EIO;
    return strcmp(actual,directory)?EIO:0;
}
