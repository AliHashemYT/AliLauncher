#pragma once
#if defined(_WIN32) && !defined(__ORBIS__)
#include <windows.h>
#include <io.h>
#include <direct.h>
#include <sys/stat.h>
#include <string.h>
static int lc_lstat(const char*path,struct stat*out){DWORD a=GetFileAttributesA(path);if(a==INVALID_FILE_ATTRIBUTES){errno=ENOENT;return -1;}if(a&FILE_ATTRIBUTE_REPARSE_POINT){memset(out,0,sizeof(*out));out->st_mode=0120000;return 0;}return stat(path,out);}
#define lstat lc_lstat
#define S_ISLNK(m) (((m)&0170000)==0120000)
#define mkdir(p,m) _mkdir(p)
#define fsync _commit
#endif
