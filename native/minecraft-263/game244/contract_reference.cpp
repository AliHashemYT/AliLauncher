// AliLauncher — created and maintained by AliHashemYT.
// Execute the production file hash function and actual generated native pins.
#include "file_hash.hpp"
#include "java25_identity.h"
#include <string>
static std::string local(const char* path,const char* app,const char* content){
    if(!strncmp(path,"/app0/",6))return std::string(app)+"/"+(path+6);
    const char* prefix="/data/ps4java/port263/content/";
    if(!strncmp(path,prefix,strlen(prefix)))return std::string(content)+"/"+(path+strlen(prefix));
    return "";
}
int main(int argc,char** argv){
    if(argc!=3 && !(argc==4 && !strcmp(argv[3],"early-only")))return 2;
    uint64_t observed=0;
    int image=ps4java_entry_file_hash(local("/app0/jre25/lib/modules",argv[1],argv[2]).c_str(),ALI25_IMAGE_BYTES,ALI25_IMAGE_SHA,&observed);
    int jar=ps4java_entry_file_hash(local("/app0/game263/boot.jar",argv[1],argv[2]).c_str(),ALI25_JAR_BYTES,ALI25_JAR_SHA,&observed);
    unsigned checks=0,failures=0;unsigned long long failureMask=0;
    if(argc==3)for(const auto& input:game_inputs){
        std::string path=local(input.path,argv[1],argv[2]);if(path.empty())return 3;
        int result=ps4java_entry_file_hash(path.c_str(),input.bytes,input.sha,&observed);
        if(result){++failures;failureMask|=1ULL<<checks;}++checks;
    }
    printf("{\"earlyImageCode\":%d,\"earlyJarCode\":%d,\"tableChecks\":%u,\"tableFailures\":%u,\"tableFailureMask\":%llu,\"hostEproto\":%d}\n",image,jar,checks,failures,failureMask,EPROTO);
    return 0;
}
