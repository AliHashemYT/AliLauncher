// Execute the same bounded SHA-256/length check used before real Minecraft.
#include "file_hash.hpp"
#include "minecraft_inputs.h"
#include <string>
#include <stdio.h>
int main(int argc,char** argv){
    if(argc!=2)return 2;
    unsigned failures=0;
    for(unsigned i=0;i<sizeof(mc_inputs)/sizeof(mc_inputs[0]);++i){
        const auto& input=mc_inputs[i];
        if(strncmp(input.path,"/app0/",6))return 3;
        std::string local=std::string(argv[1])+"/"+(input.path+6);
        uint64_t observed=0;
        int code=ps4java_entry_file_hash(local.c_str(),input.bytes,input.sha256,&observed);
        printf("input=%u code=%d observed=%llu expected=%llu path=%s\n",i,code,
            (unsigned long long)observed,input.bytes,input.path);
        if(code)++failures;
    }
    printf("failures=%u EPROTO=%d\n",failures,EPROTO);
    return failures?1:0;
}
