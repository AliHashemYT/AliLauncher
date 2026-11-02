#include "ui.h"
#include "font.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <vector>
#include <assert.h>
int main(int argc,char**argv){
 assert(argc==3);LcStore s;assert(!lc_init(&s,argv[1]));LcInstance a,b;assert(!lc_create(&s,"My Adventure","vanilla",1536,&a));
 assert(lc_create(&s,"../outside","vanilla",1536,&b));assert(lc_create(&s,"Bad","vanilla",4096,&b));
 std::string path=std::string(argv[1])+"/instances/"+a.id+"/game/saves/test.dat";FILE*f=fopen(path.c_str(),"wb");assert(f);fputs("save-bytes",f);fclose(f);
 assert(!lc_clone(&s,&a,"Adventure Copy",&b,nullptr));std::string copy=std::string(argv[1])+"/instances/"+b.id+"/game/saves/test.dat";f=fopen(copy.c_str(),"rb");assert(f);char bytes[20]={};assert(fread(bytes,1,10,f)==10&&!strcmp(bytes,"save-bytes"));fclose(f);
 assert(!lc_memory(&s,&b,2048));assert(!lc_rename(&s,&b,"Renamed Copy"));assert(!lc_select(&s,&a,0));assert(lc_trash(&s,&a));assert(lc_clone(&s,&a,"Busy",&b,nullptr));assert(!lc_release(&s));
 LcUi u;assert(!lc_input(u,s,LC_R1,&b)&&u.tab==1);assert(!lc_input(u,s,LC_CROSS,&b)&&u.modal==1);
 u.edit="Controller Name";assert(!lc_input(u,s,LC_TRIANGLE,&b)&&!u.modal&&s.count==3);u.tab=0;u.selected=0;
 FILE*ff=fopen(argv[2],"rb");assert(ff);std::vector<unsigned char>font(LC_FONT_BYTES);assert(fread(font.data(),1,font.size(),ff)==font.size());fclose(ff);
 std::vector<uint32_t>pixels(1280*720);lc_draw(pixels.data(),font.data(),u,s,true,false);f=fopen("home.ppm","wb");fprintf(f,"P6\n1280 720\n255\n");for(auto p:pixels){unsigned char rgb[]={(unsigned char)(p>>16),(unsigned char)(p>>8),(unsigned char)p};fwrite(rgb,1,3,f);}fclose(f);
 assert(!lc_trash(&s,&a));assert(s.count==2);f=fopen(path.c_str(),"rb");assert(!f);printf("STORE_UI_REFERENCE_PASS create_clone_independent_bytes_rename_ram_lock_trash_controller_keyboard=true\n");return 0;
}
