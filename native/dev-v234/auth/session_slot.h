// AliLauncher — created and maintained by AliHashemYT.
// Nonsecret client identity only. Never accepts a filesystem path or token.
#pragma once
#include <string>
inline bool ali_account_client_slot(const char*client,std::string&slot){
 slot.clear();if(!client)return false;std::string id=client;if(id.size()!=36)return false;
 std::string hex;bool nonzero=false;
 for(size_t i=0;i<id.size();++i){
  unsigned char c=(unsigned char)id[i];
  if(i==8||i==13||i==18||i==23){if(c!='-')return false;continue;}
  if(c>='A'&&c<='F')c=(unsigned char)(c-'A'+'a');
  if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;
  hex+=(char)c;nonzero|=c!='0';
 }
 if(!nonzero||hex.size()!=32)return false;slot="/refresh-client-"+hex;return true;
}
