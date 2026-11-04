/* AliLauncher by AliHashemYT. Windows-only boundary for upstream path reference. */
#pragma once
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <direct.h>
#include <errno.h>
#include <cstddef>
static int host_mkdir248(const char*p,int){return _mkdir(p);}
#define mkdir(p,m) host_mkdir248(p,m)
