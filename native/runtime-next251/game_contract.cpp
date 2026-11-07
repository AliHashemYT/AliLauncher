// AliLauncher — created and maintained by AliHashemYT.
// Real native hash code with the generated >64-input table; no bitmask overflow.
#include "file_hash.hpp"
#include "java25_identity.h"
#include <string>
static std::string local(const char*path,const char*app,const char*content){
 if(!strncmp(path,"/app0/",6))return std::string(app)+"/"+(path+6);
 const char*prefix="/data/ps4java/port263/content/";if(!strncmp(path,prefix,strlen(prefix)))return std::string(content)+"/"+(path+strlen(prefix));return "";
}
int main(int argc,char**argv){if(argc!=3)return 2;unsigned failures=0,checks=0;uint64_t observed=0;
 int image=ps4java_entry_file_hash(local("/app0/jre25/lib/modules",argv[1],argv[2]).c_str(),ALI25_IMAGE_BYTES,ALI25_IMAGE_SHA,&observed);
 int jar=ps4java_entry_file_hash(local("/app0/game263/boot.jar",argv[1],argv[2]).c_str(),ALI25_JAR_BYTES,ALI25_JAR_SHA,&observed);
 printf("{\"failedIndexes\":[");for(const auto&i:game_inputs){std::string p=local(i.path,argv[1],argv[2]);if(p.empty())return 3;int result=ps4java_entry_file_hash(p.c_str(),i.bytes,i.sha,&observed);if(result){printf("%s%u",failures?",":"",checks);failures++;}checks++;}
 printf("],\"checks\":%u,\"failures\":%u,\"earlyImage\":%d,\"earlyJar\":%d}\n",checks,failures,image,jar);return 0;
}
