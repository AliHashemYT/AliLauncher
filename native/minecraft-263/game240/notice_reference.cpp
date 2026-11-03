/* AliLauncher by AliHashemYT. Production notice parser/formatter regression. */
#include "startup_notice.h"
#include <stdlib.h>
#include <initializer_list>
static unsigned checks;
static void require(bool v){++checks;if(!v)abort();}
static bool read(const char* text,Ali240Notice* out){FILE*f=tmpfile();require(f!=nullptr);require(fwrite(text,1,strlen(text),f)==strlen(text));rewind(f);bool r=ali240_read_notice(f,out);require(!fclose(f));return r;}
int main(){
    for(int code: {0,-1,-2,22,92,INT_MIN,INT_MAX})for(unsigned frames: {0U,1U,42U}){
        Ali240Notice in;in.code=code;in.phase=11;in.submitted=frames;in.acknowledged=frames;in.presentationEvidence=true;
        char text[256],message[320];int n=ali240_write_notice(text,sizeof(text),in);require(n>0&&size_t(n)<sizeof(text));Ali240Notice out;
        require(read(text,&out));require(out.code==code&&out.phase==11&&out.submitted==frames&&out.acknowledged==frames&&out.presentationEvidence);
        require(ali240_notice_text(out,message,sizeof(message))==(code!=0||frames==0));
        if(!code&&!frames)require(strstr(message,"before its first displayed frame")&&strstr(message,"native exit 0"));
    }
    Ali240Notice out;require(read("code=0\nphase=11\n",&out));require(!out.presentationEvidence);char message[320];require(!ali240_notice_text(out,message,sizeof(message)));
    require(read("code=-1\nphase=11\n",&out));require(ali240_notice_text(out,message,sizeof(message))&&strstr(message,"code -1"));
    for(const char* bad: {"","code=0\n","phase=11\n","code=0\ncode=0\nphase=11\n","code=2147483648\nphase=11\n","code=-2147483649\nphase=11\n","code=0\nphase=-1\n","code=0\nphase=10001\n","code=0\nphase=11\nschema=2\n","code=0\nphase=11\nschema=3\nsubmitted=1\nacknowledged=1\n","code=0\nphase=11\nschema=2\nsubmitted=0\nacknowledged=1\n","code=0\nphase=11\nschema=2\nsubmitted=-1\nacknowledged=0\n","code=0\nphase=11\naccount=forbidden\n"})require(!read(bad,&out));
    char huge[300];memset(huge,'1',299);huge[299]=0;require(!read(huge,&out));
    printf("STARTUP_NOTICE240_PASSED checks=%u nativeZeroExitPreserved=true legacyCompatible=true\n",checks);
}
