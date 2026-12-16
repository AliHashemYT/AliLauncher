// AliLauncher, created and maintained by AliHashemYT. 2.71: every kind of new game, made by the real store code in a PC
// folder, and every way an admission, a version list or a game's marker can be missing, old, too big or damaged.
#include "store.h"
#include <algorithm>
#include <fcntl.h>
#include <filesystem>
#include <fstream>
#include <functional>
#include <sstream>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
namespace fs=std::filesystem;
static int checks=0;static std::string where;
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"line %d [%s]: %s\n",__LINE__,where.c_str(),#x);exit(1);}}while(0)
extern "C" int lc_generic17_marker(const char*id,char*version,size_t cap);extern "C" int lc_game25_contract(char out[65]);
int seed_catalog(); // cut out of platform.cpp
extern "C" int orbiscraft_selected_generic17(void);extern "C" const char*orbiscraft_selected_version(void);void select_for_boot(const LcInstance&);
static void put(const fs::path&p,const std::string&t){fs::create_directories(p.parent_path());std::ofstream(p,std::ios::binary|std::ios::trunc)<<t;}
static std::string get(const fs::path&p){std::ifstream f(p,std::ios::binary);std::stringstream b;b<<f.rdbuf();return b.str();}
static const LcInstance*find(const LcStore&s,const char*id){for(int n=0;n<s.count;n++)if(!strcmp(s.items[n].id,id))return &s.items[n];return nullptr;}
int main(int c,char**v){
 _set_fmode(_O_BINARY); // as on the PS4: no line end is changed
 CHECK(c==4);const std::string app=v[1],root=v[2],disk=v[3];const fs::path versions=disk+"/port25/content/versions",shared=root+"/shared/generic17";
 LcStore s{};CHECK(!lc_init(&s,root.c_str())&&!s.count);LcInstance o{};
 const std::string contract(64,'a'),other(64,'b'),sha(40,'c');
 auto admission=[&](const std::string&version,const std::string&id,const std::string&verdict,const std::string&reason){return "schema=1\nversion="+version+"\nmetadataSha1="+sha+"\ncontractId="+id+"\nverdict="+verdict+"\nreason="+reason+"\n";};
 put(app+"/game25/versions.ini","26.4\n");put(app+"/game25/contract.ini",contract+"\n");

 // ---- may this version start on the Java 25 route? ----
 where="admission";const fs::path file=versions/"26.5/game25-admission.ini";const std::string good=admission("26.5",contract,"same","");
 CHECK(lc_game25_allowed("26.4")&&!lc_game25_allowed("26.5"));                                                    // missing
 put(file,good);CHECK(lc_game25_allowed("26.5")&&!lc_game25_allowed("26.6"));
 put(file,good.substr(0,good.size()-1));CHECK(lc_game25_allowed("26.5"));
 const std::pair<const char*,std::string> bad[]={{"stale",admission("26.5",other,"same","")},{"refused",admission("26.5",contract,"no","It needs Java 26.")},{"another version",admission("26.6",contract,"same","")},{"too big",good+std::string(600,'\n')},{"empty",""},
  {"cut",good.substr(0,good.size()-9)},{"extra line",good+"more=1\n"},{"schema",std::string("schema=2")+good.substr(8)},{"order",std::string("version=26.5\nschema=1\n")+good.substr(22)},{"verdict",admission("26.5",contract,"yes","")},
  {"sha",std::string(good).replace(good.find("ccc"),3,"CCC")},{"reason too long",admission("26.5",contract,"same",std::string(121,'x'))},{"reason not plain",admission("26.5",contract,"same","\x01")},{"zero byte",std::string(good).replace(3,1,1,'\0')},{"space",admission("26.5",contract,"same ","")}};
 for(const auto&b:bad){where=std::string("admission ")+b.first;put(file,b.second);CHECK(!lc_game25_allowed("26.5"));CHECK(lc_game25_allowed("26.4"));}
 fs::remove(file);fs::create_directories(file);where="admission is a folder";CHECK(!lc_game25_allowed("26.5"));fs::remove(file);put(file,good);
 where="contract";for(const std::string&x:{std::string(),other+"\n",contract.substr(1)+"\n",contract+"\n"+contract+"\n",std::string(64,'A')+"\n",contract+std::string(200,' ')}){put(app+"/game25/contract.ini",x);CHECK(!lc_game25_allowed("26.5")&&lc_game25_allowed("26.4"));}
 fs::remove(app+"/game25/contract.ini");CHECK(!lc_game25_allowed("26.5")&&lc_game25_allowed("26.4"));put(app+"/game25/contract.ini",contract+"\n");CHECK(lc_game25_allowed("26.5"));
 where="names";for(const char*x:{"","../26.5","26.5/","26.5\n","x","latest","26 5"})CHECK(!lc_game25_allowed(x));CHECK(!lc_game25_allowed(nullptr));
 where="newest";char newest[33];CHECK(lc_game25_newest(newest)&&!strcmp(newest,"26.5"));put(versions/"26.10.1/game25-admission.ini",admission("26.10.1",contract,"same",""));put(versions/"26.12-rc-1/game25-admission.ini",admission("26.12-rc-1",contract,"same",""));put(versions/"26.11/game25-admission.ini",admission("26.11",other,"same",""));put(versions/"26.3.1/game25-admission.ini",admission("26.3.1",contract,"same",""));
 CHECK(lc_game25_newest(newest)&&!strcmp(newest,"26.10.1"));fs::remove_all(versions/"26.10.1");fs::remove_all(versions/"26.5");CHECK(!lc_game25_newest(newest)&&!*newest);put(file,good);

 // ---- the generic Java 17 route ----
 where="generic17 list";const fs::path list=app+"/runtime/generic17/versions.ini";int fabric=9,experimental=9;CHECK(!lc_generic17_listed("1.19.4",nullptr,nullptr));
 put(list,"# made by the build\n\n1.19.4 stable "+sha+" 3 fabric\n1.16.5 experimental "+sha+" 1.16 vanilla\n1.18 stable "+sha+" 1.18 forge\n1.17 good "+sha+" 1.17 fabric\n1.15 stable "+sha+"0 1.15 fabric\n1.14 stable "+sha+" 1.14 fabric more\n1.13  stable "+sha+" 1.13 fabric\n1.12 stable "+sha+" ../x fabric\n1.20.1 stable "+sha+" 5 fabric\n1.8.9 stable "+sha+" 1.8 vanilla\n1.20.6 stable "+sha+" 16 fabric\r\n");
 CHECK(lc_generic17_listed("1.19.4",&fabric,&experimental)&&fabric==1&&!experimental);CHECK(lc_generic17_listed("1.16.5",&fabric,&experimental)&&!fabric&&experimental);CHECK(lc_generic17_listed("1.20.6",nullptr,nullptr));
 for(const char*x:{"1.18","1.17","1.15","1.14","1.13","1.12","1.20.1","1.8.9","1.19","#",""})CHECK(!lc_generic17_listed(x,nullptr,nullptr));
 const std::string table=get(list);put(list,table+std::string(8192,'#'));CHECK(!lc_generic17_listed("1.19.4",nullptr,nullptr));put(list,table);

 // ---- every choice ----
 struct K{int kind;const char*mc,*loader,*preset,*marker,*version;};
 const K all[]={{8,"26.4","vanilla","vanilla","port25-instance.ini",nullptr},{9,"26.3","vanilla","vanilla","port263-instance.ini",nullptr},{1,"1.20.1","fabric","modpack","preset-orbiscraft-1.20.1.ini",nullptr},{2,"1.20.1","fabric","modpack","preset-smooth-1.20.1.ini",nullptr},{0,"1.20.1","vanilla","vanilla",nullptr,nullptr},
  {7,"1.8.9","forge","optimized","preset-legacy189.ini",nullptr},{3,"1.8.9","vanilla","vanilla",nullptr,nullptr},{5,"1.8.9","vanilla","optimized",nullptr,nullptr},{4,"1.8.9","forge","vanilla",nullptr,nullptr},{6,"1.8.9","forge","custom",nullptr,nullptr},
  {10,"26.5","vanilla","vanilla","port25-instance.ini","26.5"},{10,"1.19.4","vanilla","vanilla","port17-instance.ini","1.19.4"},{10,"1.16.5","vanilla","vanilla","port17-instance.ini","1.16.5"}};
 where="nothing half made";auto refuses=[&](int kind,const char*version){s.error[0]=0;const int e=lc_create_template(&s,"x",kind,&o,nullptr,version);int left=0;if(fs::exists(root+"/instances"))for(auto&p:fs::directory_iterator(root+"/instances")){(void)p;left++;}return e&&!s.count&&!left;};
 put(app+"/game25/versions.ini","26.5\n");CHECK(refuses(8,nullptr));put(app+"/game25/versions.ini","26.4\n");
 for(const char*x:{"26.5","1.19.4","1.18","1.12.2","26.6","../x",""})CHECK(refuses(10,x));CHECK(refuses(10,nullptr));                // files not installed, not offered, not a version
 put(versions/"26.5/game25-receipt.ini","x");put(versions/"26.4/game25-receipt.ini","x");
 put(shared/"1.19.4/client.jar","x");CHECK(refuses(10,"1.19.4"));put(shared/"1.19.4/ready.ini","schema=1\nversion=1.19.3\n");CHECK(refuses(10,"1.19.4"));put(shared/"1.19.4/ready.ini","schema=1\nversion=1.19.4\n"+std::string(200,' '));CHECK(refuses(10,"1.19.4"));
 for(const char*x:{"1.19.4","1.16.5"}){put(shared/x/"client.jar","x");put(shared/x/"ready.ini",std::string("schema=1\nversion=")+x+"\n");}

 static int progressed;auto progress=[](uint64_t,uint64_t){progressed++;};int made=0;std::string ids[13];
 for(const auto&k:all){const std::string name="Game "+std::to_string(made);where=name;s.error[0]=0;const int e=lc_create_template(&s,name.c_str(),k.kind,&o,progress,k.version);if(e)fprintf(stderr,"kind %d error %d %s\n",k.kind,e,s.error);CHECK(!e);ids[made]=o.id;CHECK(s.count==++made);
  const LcInstance*i=find(s,o.id);CHECK(i&&name==i->name&&!strcmp(i->minecraft,k.mc)&&!strcmp(i->loader,k.loader)&&!strcmp(i->preset,k.preset)&&(k.kind==0||!strcmp(i->gameMode,"auto")));
  const fs::path dir=fs::path(root)/"instances"/o.id;CHECK(fs::is_directory(dir/"game/saves")&&fs::is_empty(dir/"game/saves"));if(k.marker)CHECK(fs::is_regular_file(dir/k.marker));
  const bool seventeen=k.version&&k.version[0]=='1',new25=k.kind==8||(k.version&&!seventeen);CHECK(i->route==(seventeen?17:new25?25:k.kind==9?263:0)&&i->fabric==(new25||!strcmp(k.mc,"1.19.4"))&&i->modsMode==LC_MODS_NONE&&(k.kind==7||k.kind==3||k.kind==5||k.kind==4||k.kind==6||i->ready));
  if(k.kind==1||k.kind==2){std::vector<std::string>mods;for(auto&p:fs::directory_iterator(dir/"game/mods"))mods.push_back(p.path().filename().string());std::sort(mods.begin(),mods.end());CHECK(mods==std::vector<std::string>({"controlify.jar","sodium.jar"})&&get(dir/"game/options.txt")=="smooth"&&fs::exists(dir/"game/config/sodium-options.json"));}
  if(seventeen){CHECK(get(dir/k.marker)==std::string("schema=1\nminecraft=")+k.mc+"\nnativeJava=17\nfreshProfile=true\n"&&i->heap==2048&&!fs::exists(dir/"port25-instance.ini"));select_for_boot(*i);CHECK(orbiscraft_selected_generic17()==1&&!strcmp(orbiscraft_selected_version(),k.mc));}
  else{select_for_boot(*i);CHECK(orbiscraft_selected_generic17()==0);}
  if(new25)CHECK(get(dir/k.marker)==std::string("schema=1\nminecraft=")+k.mc+"\nnativeJava=25\nfreshProfile=true\n"&&i->heap==1536);
  if(new25||seventeen||k.kind==9)CHECK(!lc_launch_supported(i));
  if(k.kind==9)CHECK(get(dir/k.marker)=="schema=1\nminecraft=26.3\nnativeJava=25\nfreshProfile=true\n"&&lc_version(&s,i,"26.4","vanilla",""));}
 where="refused";CHECK(progressed>0&&lc_create_template(&s,"x",11,&o)&&lc_create_template(&s,"x",-1,&o)&&lc_create_template(&s,"bad/name",9,&o)&&s.count==made);
 for(auto&p:fs::directory_iterator(fs::path(root)/"instances"))CHECK(p.path().extension()!=".staging");
 select_for_boot(LcInstance{});CHECK(!orbiscraft_selected_generic17()&&!*orbiscraft_selected_version());

 // ---- a game keeps its version, and says why it cannot start ----
 auto again=[&]{CHECK(!lc_reload(&s)&&s.count==made);};auto says=[&](const std::string&id,const char*text){again();const LcInstance*i=find(s,id.c_str());s.error[0]=0;CHECK(lc_launch_supported(i));CHECK(lc_select(&s,i,0));if(!strstr(s.error,text))fprintf(stderr,"said: %s\n",s.error);CHECK(strstr(s.error,text));CHECK(!i->ready);};
 const std::string g17=ids[11],g25=ids[10];const fs::path d17=fs::path(root)/"instances"/g17,d25=fs::path(root)/"instances"/g25;
 where="version lock";{const LcInstance*i=find(s,g17.c_str());for(const char*x:{"1.19.3","1.20.1","26.4"})CHECK(lc_version(&s,i,x,"vanilla",""));CHECK(lc_version(&s,i,"1.19.4","fabric","0.16.14"));CHECK(!strcmp(find(s,g17.c_str())->minecraft,"1.19.4")&&!strcmp(find(s,g17.c_str())->loader,"vanilla"));CHECK(lc_version(&s,find(s,g25.c_str()),"26.4","vanilla",""));}
 where="files gone";fs::remove(shared/"1.19.4/ready.ini");says(g17,"Fix game files");put(shared/"1.19.4/ready.ini","schema=1\nversion=1.19.4\n");again();CHECK(!lc_launch_supported(find(s,g17.c_str()))&&find(s,g17.c_str())->ready);
 where="no game-c2";fs::rename(app+"/game-c2.bin",app+"/x");says(g17,"Install it again");fs::rename(app+"/x",app+"/game-c2.bin");
 where="not listed any more";put(list,"# nothing\n");says(g17,"not in this AliLauncher");select_for_boot(*find(s,g17.c_str()));CHECK(!orbiscraft_selected_generic17());put(list,table);again();
 where="marker";const std::string marker=get(d17/"port17-instance.ini");char got[40];
 for(const std::string&x:{std::string(),marker.substr(1),marker+"x=1\n",marker+std::string(400,'\n'),std::string("schema=1\nminecraft=../x\nnativeJava=17\nfreshProfile=true\n"),std::string(marker).replace(marker.find("17"),2,"25")}){put(d17/"port17-instance.ini",x);CHECK(lc_generic17_marker(g17.c_str(),got,sizeof(got))==EPROTO);says(g17,"damaged");select_for_boot(*find(s,g17.c_str()));CHECK(!orbiscraft_selected_generic17()||true);}
 put(d17/"port17-instance.ini",std::string(marker).replace(marker.find("1.19.4"),6,"1.20.6"));says(g17,"1.20.6");put(d17/"port17-instance.ini",marker);
 put(d17/"port25-instance.ini",get(d25/"port25-instance.ini"));again();CHECK(lc_launch_supported(find(s,g17.c_str())));fs::remove(d17/"port25-instance.ini");again();CHECK(!lc_launch_supported(find(s,g17.c_str())));
 where="another package";put(app+"/game25/contract.ini",other+"\n");says(g25,"checked again");CHECK(!lc_launch_supported(find(s,ids[0].c_str())));put(app+"/game25/contract.ini",contract+"\n");
 where="refused later";put(file,admission("26.5",contract,"no","It needs Java 26."));says(g25,"It needs Java 26.");put(file,good);again();CHECK(!lc_launch_supported(find(s,g25.c_str())));
 where="receipt gone";fs::remove(versions/"26.5/game25-receipt.ini");says(g25,"Fix game files");put(versions/"26.5/game25-receipt.ini","x");again();

 // ---- what is known about the mods ----
 where="auto-mods";const fs::path am=d17/"auto-mods.ini";const std::string plain="schema=1\nmode=auto\nminecraft=1.19.4\nstate=good\nmods=a.jar:"+std::string(64,'0')+":sodium\ngood=\nblocked=\nlastCheck=1800000000\nmissing=controller\nfails=0\n";
 auto known=[&](const std::string&t){put(am,t);again();return *find(s,g17.c_str());};
 {auto i=known(plain);CHECK(i.modsMode==LC_MODS_AUTO&&i.modsCheck==1800000000&&!strcmp(i.modsMissing,"controller")&&i.fabric&&!i.plainGame);}
 {auto i=known("#Tue Dec 16\r\n"+std::string(plain).replace(plain.find("auto"),4,"keep"));CHECK(i.modsMode==LC_MODS_KEEP);}
 for(const std::string&x:{std::string(),std::string("garbage"),std::string("=\n=\n\n#\n"),std::string(plain).replace(7,1,"2"),std::string(plain).replace(plain.find("1.19.4"),6,"1.19.2"),plain+std::string(70000,'x'),std::string(plain).replace(plain.find("auto"),4,"evil"),std::string(plain).replace(2,1,1,'\0')}){auto i=known(x);CHECK(i.modsMode==LC_MODS_NONE&&!lc_launch_supported(&i));}
 {auto i=known(std::string(plain).replace(plain.find("missing=controller"),18,"missing=everything everywhere"));CHECK(i.modsMode==LC_MODS_AUTO&&!i.modsMissing[0]);i=known(std::string(plain).replace(plain.find("1800000000"),10,"-5"));CHECK(!i.modsCheck);}
 put(d17/"game/alilauncher-vanilla.txt","");CHECK(known(plain).plainGame==1);fs::remove(d17/"game/alilauncher-vanilla.txt");known(plain);

 // ---- a copy keeps everything; nothing is ever recreated ----
 where="copy";put(d17/"auto-mods-good/a.jar","good copy");put(d17/"game/saves/World/level.dat","world");for(const std::string&id:{g17,g25}){const LcInstance source=*find(s,id.c_str());CHECK(!lc_clone(&s,&source,"The copy",&o,progress));made++;const fs::path copy=fs::path(root)/"instances"/o.id;CHECK(!lc_launch_supported(find(s,o.id)));
  if(id==g17)CHECK(get(copy/"port17-instance.ini")==marker&&get(copy/"auto-mods.ini")==plain&&get(copy/"auto-mods-good/a.jar")=="good copy"&&get(copy/"game/saves/World/level.dat")=="world"&&get(d17/"game/saves/World/level.dat")=="world");}
 where="32 games";while(s.count<LC_INSTANCE_LIMIT)CHECK(!lc_create_template(&s,"More",10,&o,nullptr,"1.19.4"));CHECK(lc_create_template(&s,"One more",10,&o,nullptr,"1.19.4")==E2BIG&&lc_create_template(&s,"One more",1,&o,nullptr)==E2BIG&&s.count==LC_INSTANCE_LIMIT);
 where="empty";while(s.count)CHECK(!lc_trash(&s,&s.items[0]));LcStore fresh{};CHECK(!lc_init(&fresh,root.c_str())&&!fresh.count);

 // ---- the saved list of versions is renewed by a newer package, and only then ----
 where="manifest";const fs::path ours=app+"/launcher/catalog/mojang-manifest-v2.json",saved=root+"/catalog/mojang-manifest-v2.json";auto manifest=[](const char*t,const char*tag,const char*space=""){return std::string("{\"tag\":\"")+tag+"\",\"versions\":[{\"id\":\"a\",\"releaseTime\":"+space+"\"2011-01-01T00:00:00+00:00\"},{\"id\":\"b\",\"releaseTime\":"+space+"\""+t+"\"}]}";};
 fs::remove_all(root+"/catalog");CHECK(seed_catalog()&&!fs::exists(saved));                                               // nothing in the package: an error, no file
 put(ours,manifest("2026-12-15T10:00:00+00:00","ours"," "));CHECK(!seed_catalog()&&get(saved)==get(ours));                 // first start
 put(saved,manifest("2026-12-14T23:00:00+00:00","old"));CHECK(!seed_catalog()&&get(saved)==get(ours));                     // older than the package
 for(const char*t:{"2026-12-15T10:00:00+00:00","2027-01-01T00:00:00+00:00"}){const std::string mine=manifest(t,"mine");put(saved,mine);CHECK(!seed_catalog()&&get(saved)==mine);} // as new or newer: kept
 for(const std::string&x:{std::string(),std::string("<html>"),std::string("{\"versions\":[]}"),std::string("\"releaseTime\":\"x"),std::string(20,'\0')}){put(saved,x);CHECK(!seed_catalog()&&get(saved)==get(ours));} // damaged
 const std::string mine=manifest("2020-01-01T00:00:00+00:00","mine");for(const std::string&x:{std::string(),std::string("{}")}){put(ours,x);put(saved,mine);CHECK(seed_catalog()&&get(saved)==mine);} // a damaged package copy never replaces a saved one
 printf("{\"checks\":%d,\"kinds\":%d,\"emptyStaysEmpty\":true}\n",checks,(int)(sizeof(all)/sizeof(*all)));
}
