// AliLauncher — created and maintained by AliHashemYT. Host-only policy checks.
#include "dns_config.h"
#include <assert.h>
#include <errno.h>
#include <string.h>
#include <initializer_list>
static void check(const char* text,bool valid){AliDnsConfig result={};assert((ali_dns_parse(text,strlen(text),&result)==0)==valid);}
int main(){
    check("mode=system\nprimary=\nsecondary=\n",true);
    check("mode=custom\r\nprimary=192.168.2.1\r\nsecondary=\r\n",true);
    check("mode=custom\nprimary=1.1.1.1\nsecondary=8.8.8.8\n",true);
    for(const char* text:{"mode=system\nprimary=192.168.1.1\n","mode=system\nmode=custom\n","mode=custom\nprimary=127.0.0.1\n","mode=custom\nprimary=01.2.3.4\n","mode=custom\nprimary=255.1.1.1\n","mode=custom\nprimary=1.2.3.256\n","mode=custom\nprimary=1.2.3.4\nsecondary=1.2.3.4\n","mode=system\nunknown=yes\n","primary=1.2.3.4\n"})check(text,false);
    char large[514];memset(large,'x',sizeof large);AliDnsConfig c={};assert(ali_dns_parse(large,sizeof large,&c)==EINVAL);
    const char nul[]="mode=system\n\0primary=1.2.3.4\n";assert(ali_dns_parse(nul,sizeof nul-1,&c)==EINVAL);
    return 0;
}
