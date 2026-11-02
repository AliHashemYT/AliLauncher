#pragma once
// The inherited compatibility archive aliases lstat to stat. Use directory
// entry type for no-follow semantics, failing closed when that type is unknown.
#if defined(__ORBIS__) || defined(LC_DIRENT_REFERENCE)
#if !defined(LC_DIRENT_REFERENCE)
#include <sys/stat.h>
#include <dirent.h>
#include <errno.h>
#include <string.h>
#include <string>
#endif
static int lc_orbis_lstat(const char*path,struct stat*out){
 if(!path||!out){errno=EINVAL;return -1;}
 std::string p=path;if(p.empty()||p.size()>1023||p.find("..")!=std::string::npos){errno=EINVAL;return -1;}
 if(p=="/")return stat(path,out);
 size_t slash=p.rfind('/');if(slash==std::string::npos||slash+1==p.size()){errno=EINVAL;return -1;}
 std::string parent=slash? p.substr(0,slash):"/",name=p.substr(slash+1);
 DIR*d=opendir(parent.c_str());if(!d)return -1;unsigned type=0;bool found=false;
 struct dirent*e;while((e=readdir(d)))if(name==e->d_name){type=e->d_type;found=true;break;}
 int saved=errno;closedir(d);
 if(!found){errno=ENOENT;return -1;}
 if(type==DT_LNK){memset(out,0,sizeof(*out));out->st_mode=S_IFLNK;return 0;}
 if(type!=DT_DIR&&type!=DT_REG){errno=ENOTSUP;return -1;}
 errno=saved;return stat(path,out);
}
#define lstat lc_orbis_lstat
#endif
