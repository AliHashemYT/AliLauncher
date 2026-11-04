// AliLauncher — created and maintained by AliHashemYT.
// Relative I/O uses the existing orbis-compat anchor, never a fabricated OS cwd.
#pragma once
#include <sys/stat.h>
#if !defined(LC_DIRENT_REFERENCE)
#include <dirent.h>
#endif
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <string>
#include "nofollow.h"
#include "orbis_paths.h"
static int ali248_startup_paths(const char* directory,void(*observe)(const char*,int)=nullptr){
    auto note=[&](const char*stage,int result){if(observe)observe(stage,result);return result;};
    if(!directory||directory[0]!='/'||strlen(directory)>511)return note("startup-anchor-directory-invalid",EINVAL);
    struct stat st={};if(lstat(directory,&st))return note("startup-anchor-instance-stat",errno>0?errno:EIO);
    if(S_ISLNK(st.st_mode))return note("startup-anchor-instance-type",ELOOP);
    if(!S_ISDIR(st.st_mode))return note("startup-anchor-instance-type",ENOTDIR);
    note("startup-anchor-instance-validated",0);
    char path[640];int n=snprintf(path,sizeof(path),"%s/logs",directory);
    if(n<0||size_t(n)>=sizeof(path))return note("startup-anchor-path-size",ENAMETOOLONG);
    if(mkdir(path,0700)&&errno!=EEXIST)return note("startup-anchor-logs-create",errno>0?errno:EIO);
    if(lstat(path,&st))return note("startup-anchor-logs-stat",errno>0?errno:EIO);
    if(S_ISLNK(st.st_mode))return note("startup-anchor-logs-type",ELOOP);
    if(!S_ISDIR(st.st_mode))return note("startup-anchor-logs-type",ENOTDIR);
    note("startup-anchor-logs-validated",0);
    orbis_set_anchor_root(directory);
    char resolved[1024],expected[640];n=snprintf(expected,sizeof(expected),"%s/logs/latest.log",directory);
    if(n<0||size_t(n)>=sizeof(expected))return note("startup-anchor-log-path-size",ENAMETOOLONG);
    const char* actual=orbis::anchorPath("logs/latest.log",resolved,sizeof(resolved));
    // The upstream anchor is immutable after first use. Detect a late setter;
    // never accept a log/save path silently anchored in a different instance.
    if(!actual||strcmp(actual,expected))return note("startup-anchor-selection-mismatch",EBUSY);
    note("startup-anchor-relative-log-path-verified",0);
    return 0;
}
