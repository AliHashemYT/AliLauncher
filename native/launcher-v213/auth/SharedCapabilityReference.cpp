#include "shared_capability.h"
#include <map>
#include <memory>
#include <string.h>
#include <stdio.h>
#include <errno.h>
#include <stdexcept>
struct Object {std::vector<unsigned char>data;bool privateOwner=true;};
static std::map<std::string,std::shared_ptr<Object>> objects;
static std::map<int,std::shared_ptr<Object>> handles;
static int64_t tick=1000;static int sequence=3,randomSequence=0,mapFailure=0;static unsigned checks=0;
static void check(bool b){++checks;if(!b)throw std::runtime_error("Shared-capability fixture assertion");}
static int openObject(const char*n,bool create){auto it=objects.find(n);if(create){if(it!=objects.end())return -EEXIST;objects[n]=std::make_shared<Object>();}else if(it==objects.end())return -ENOENT;int fd=sequence++;handles[fd]=objects[n];return fd;}
static int resize(int fd,size_t n){handles.at(fd)->data.resize(n);return 0;}
static int validate(int fd,size_t n){auto p=handles.at(fd);return p->privateOwner&&p->data.size()==n?0:EACCES;}
static int mapObject(int fd,size_t,void**out){if(mapFailure)return mapFailure;*out=handles.at(fd)->data.data();return 0;}
static int unmapObject(void*,size_t){return 0;}
static int closeObject(int fd){return handles.erase(fd)?0:EBADF;}
static int unlinkObject(const char*n){return objects.erase(n)?0:ENOENT;}
static int randomBytes(unsigned char*p,size_t n){++randomSequence;for(size_t i=0;i<n;i++)p[i]=(unsigned char)(randomSequence+i);return 0;}
static int64_t now(){return tick;}
static const AccountSharedOps ops={openObject,resize,validate,mapObject,unmapObject,closeObject,unlinkObject,randomBytes,now};
static bool zero(const std::vector<unsigned char>&v){for(auto n:v)if(n)return false;return true;}
int main(){try{
 std::string synthetic="SYNTHETIC_CAPABILITY_ONLY";std::vector<unsigned char>payload(synthetic.begin(),synthetic.end()),received;std::string name;
 check(account_shared::prepare(ops,payload,name)==0);check(account_shared::validName(name));check(handles.empty());
 auto retained=objects.at(name);handles.clear(); // Model LoadExec closing every descriptor.
 check(account_shared::receive(ops,name,received)==0);check(received==payload);check(objects.empty());check(handles.empty());check(zero(retained->data));
 check(account_shared::receive(ops,name,received)==ENOENT);check(received.empty());
 for(std::string bad:{"","/other-name","/orbiscraft-188-../../x","/orbiscraft-188-0000000000000000000000000000000G"}){received=payload;check(account_shared::receive(ops,bad,received)==EINVAL);check(received.empty());}
 check(account_shared::prepare(ops,payload,name)==0);retained=objects.at(name);tick+=121;check(account_shared::receive(ops,name,received)==EPROTO);check(received.empty());check(zero(retained->data));
 check(account_shared::prepare(ops,payload,name)==0);retained=objects.at(name);retained->data[12]=0xff;retained->data[13]=0xff;check(account_shared::receive(ops,name,received)==EPROTO);check(zero(retained->data));
 check(account_shared::prepare(ops,payload,name)==0);retained=objects.at(name);retained->privateOwner=false;check(account_shared::receive(ops,name,received)==EACCES);check(received.empty());retained->privateOwner=true;check(account_shared::discard(ops,name)==0);check(zero(retained->data));
 check(account_shared::prepare(ops,payload,name)==0);retained=objects.at(name);retained->data.resize(32);check(account_shared::receive(ops,name,received)==EACCES);check(received.empty());objects.clear();
 mapFailure=ENOMEM;check(account_shared::prepare(ops,payload,name)==ENOMEM);check(name.empty());check(objects.empty());check(handles.empty());mapFailure=0;
 check(account_shared::prepare(ops,std::vector<unsigned char>(4097,1),name)==EINVAL);check(account_shared::prepare(ops,{},name)==EINVAL);
 check(account_shared::prepare(ops,payload,name)==0);retained=objects.at(name);check(account_shared::discard(ops,name)==0);check(zero(retained->data));check(objects.empty());check(handles.empty());
 printf("SHARED_CAPABILITY_REFERENCE_PASS checks=%u descriptorInheritanceRequired=false expired_replay_bad_permissions_rejected=true zeroed=true realOrbisNamespaceTested=false\n",checks);return 0;
}catch(const std::exception&e){fprintf(stderr,"%s\n",e.what());return 1;}}
