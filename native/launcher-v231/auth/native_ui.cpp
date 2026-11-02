#include <time.h>
#include <unistd.h>
#include "native_ui.h"
#include "input.h"
#include "font.h"
#include <orbis/VideoOut.h>
#include <orbis/UserService.h>
#include <orbis/Pad.h>
#include <orbis/Sysmodule.h>
#include <orbis/libkernel.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <algorithm>
#include <string>
extern "C" void ps4java_session_poll(uint64_t);
extern "C" int orbiscraft_auth_abort_launcher(void);
#include "qrcodegen/qrcodegen.h"

namespace {
struct AuthScreen {
 int video=-1,pad=-1,user=-1,current=0;void*memory=nullptr;off_t offset=0;
 bool allocated=false,ready=false,cancelled=false;int64_t serial=0;uint32_t prior=0;uint64_t nextDraw=0;
 unsigned char*font=nullptr;uint32_t*frames[2]={};std::string code,uri,message,stage,registration,storage;bool thirdParty=false,remembered=false;
 int mode=0,selection=0,secretLength=0;bool accepted=false,awaitRelease=false;char secret[128]={};std::string title,detail,options[3];
 uint8_t qr[qrcodegen_BUFFER_LEN_FOR_VERSION(6)]={};bool qrReady=false;
 orbiscraft::PhysicalInput hid;orbiscraft::Input input;orbiscraft::Events events;
 static constexpr size_t bytes=(2*1280*720*4+0x1fffff)&~size_t(0x1fffff);
 void rect(uint32_t*p,int x,int y,int w,int h,uint32_t c){for(int yy=std::max(0,y);yy<std::min(720,y+h);yy++)for(int xx=std::max(0,x);xx<std::min(1280,x+w);xx++)p[yy*1280+xx]=c;}
 void text(uint32_t*p,int x,int y,const std::string&s,int size,uint32_t color,int bound=1220){
  for(unsigned char c:s){if(c<32||c>126)c='?';const auto&g=LC_GLYPHS[size][c-32];if(x+g.advance>bound)break;
   for(int b=0;b<g.h;b++)for(int a=0;a<g.w;a++){int xx=x+g.left+a,yy=y+g.top+b;if(xx<0||xx>=1280||yy<0||yy>=720)continue;unsigned alpha=font[g.offset+b*g.w+a];uint32_t old=p[yy*1280+xx],v=0xff000000;for(int sh=0;sh<24;sh+=8)v|=((((color>>sh)&255)*alpha+((old>>sh)&255)*(255-alpha))/255)<<sh;p[yy*1280+xx]=v;}x+=g.advance;
  }
 }
 void eraseSecret(){volatile char*p=secret;for(size_t n=0;n<sizeof(secret);n++)p[n]=0;secretLength=0;}
 void activate(){
  if(mode==1){accepted=true;return;}if(mode!=2)return;
  if(selection<95){if(secretLength<128)secret[secretLength++]=char(32+selection);}
  else if(selection==95){if(secretLength)secret[--secretLength]=0;}
  else if(selection==96)accepted=true;else cancelled=true;
 }
 void navigate(int delta){if(mode==1)selection=(selection+delta+3)%3;else if(mode==2)selection=(selection+delta+98)%98;}
 int open(){
  if(ready)return 0;if(video>=0||allocated)return EBUSY;
  // The launcher initializes these APIs once before starting the service JVM.
  // This screen only borrows fresh handles after the frontend releases its pad.
  int c=sceUserServiceGetInitialUser(&user);if(c||user<0)return c?c:EINVAL;
  // An absent controller does not prevent a connected keyboard/mouse from cancelling.
  pad=scePadOpen(user,0,0,nullptr);
  input.viewport(1280,720);c=hid.open(user);if(c)return c;
  font=(unsigned char*)malloc(LC_FONT_BYTES);if(!font)return ENOMEM;
  FILE*f=fopen("/app0/launcher/font.bin","rb");if(!f)return EIO;
  bool complete=fread(font,1,LC_FONT_BYTES,f)==LC_FONT_BYTES;fclose(f);if(!complete)return EIO;
  video=sceVideoOutOpen(ORBIS_VIDEO_USER_MAIN,ORBIS_VIDEO_OUT_BUS_MAIN,0,nullptr);if(video<0)return video;
  c=sceKernelAllocateDirectMemory(0,sceKernelGetDirectMemorySize(),bytes,0x200000,3,&offset);if(c)return c;allocated=true;
  c=sceKernelMapDirectMemory(&memory,bytes,0x33,0,offset,0x200000);if(c)return c;
  frames[0]=(uint32_t*)memory;frames[1]=frames[0]+1280*720;
  OrbisVideoOutBufferAttribute attributes={};sceVideoOutSetBufferAttribute(&attributes,0x80000000,1,0,1280,720,1280);
  c=sceVideoOutRegisterBuffers(video,0,(void*const*)frames,2,&attributes);if(c)return c;
  c=sceVideoOutSetFlipRate(video,0);if(c)return c;ready=true;return 0;
 }
 int draw(){
  if(!ready)return EINVAL;uint32_t*p=frames[current];rect(p,0,0,1280,720,0xff10151f);rect(p,38,34,1204,90,0xff192230);
  text(p,65,51,"AliLauncher by AliHashemYT / Microsoft sign-in",1,0xff78edbc);
  if(mode==1){
   text(p,65,158,title,1,0xffedf3fb);
   for(size_t n=0;n<detail.size();n+=90)text(p,65,218+int(n/90)*29,detail.substr(n,90),0,0xff96a7bd);
   for(int n=0;n<3;n++){rect(p,65,374+n*69,1148,57,n==selection?0xff287052:0xff192230);text(p,87,386+n*69,options[n],1,0xffedf3fb);}
   text(p,65,650,"D-pad / arrow keys: choose    Cross / Enter / click: accept    Circle / Escape: cancel",0,0xff96a7bd);
  }else if(mode==2){
   text(p,65,151,title,1,0xffedf3fb);text(p,65,195,"LOCAL VAULT PASSWORD - never enter your Microsoft password here.",0,0xffffc47d);
   text(p,65,235,std::string(size_t(std::min(secretLength,72)),'*')+"  ("+std::to_string(secretLength)+" / 128)",0,0xffedf3fb);
   for(int n=0;n<98;n++){int x=65+(n%14)*80,y=292+(n/14)*44;rect(p,x,y,73,38,n==selection?0xff287052:0xff192230);std::string label=n<95?(n==0?"SP":std::string(1,char(32+n))):(n==95?"DEL":n==96?"OK":"BACK");text(p,x+9,y+5,label,0,0xffedf3fb,x+72);}
   text(p,65,618,"Physical keyboard: type / Backspace / Enter. Controller: D-pad + Cross, Square deletes.",0,0xff96a7bd);
   text(p,65,653,"Use 12-128 printable ASCII characters. Circle / Escape cancels and clears entry.",0,0xff96a7bd);
  }else{
  text(p,64,162,"Sign in to Minecraft Java Edition",2,0xffedf3fb);
  text(p,66,249,"Open this address on your phone or another device:",0,0xff96a7bd);text(p,66,294,uri.empty()?"Waiting for a secure Microsoft response...":uri,1,0xffedf3fb);
  rect(p,65,366,790,108,0xff192230);text(p,95,387,code.empty()?"Preparing sign-in":code,2,0xff78edbc,840);
  if(qrReady){int size=qrcodegen_getSize(qr),scale=260/(size+8),left=920,top=249;rect(p,left,top,(size+8)*scale,(size+8)*scale,0xffffffff);for(int y=0;y<size;y++)for(int x=0;x<size;x++)if(qrcodegen_getModule(qr,x,y))rect(p,left+(x+4)*scale,top+(y+4)*scale,scale,scale,0xff000000);}
  text(p,65,514,stage.empty()?"Your password is entered only on Microsoft's page.":stage,0,0xff96a7bd);
  text(p,65,565,"Circle / Escape / Right mouse button: cancel",0,0xffff9aa7);
  text(p,65,598,"Microsoft app: "+registration+(thirdParty?" (private development)":""),0,0xffffc47d);
  text(p,65,632,storage.empty()?"Account storage: PS4 encrypted SaveData when available; Sign Out in Settings.":storage,0,0xff96a7bd);
  text(p,65,666,"Verify the app name on Microsoft's page before consent. Ownership is checked before play.",0,0xff96a7bd);
  }
  if(input.mouseConnected())orbiscraft::drawCursor(p,1280,720,input.x(),input.y());
  int c=sceVideoOutSubmitFlip(video,current,ORBIS_VIDEO_OUT_FLIP_VSYNC,++serial);if(c)return c;
  for(int i=0;i<500;i++){OrbisVideoOutFlipStatus status={};c=sceVideoOutGetFlipStatus(video,&status);if(c)return c;if(status.flipArg==serial){current=1-current;return 0;}sceKernelUsleep(1000);}
  return ETIMEDOUT;
 }
 int poll(){
  ps4java_session_poll(sceKernelGetProcessTime()); // Device-code waiting is responsive native activity, not a hung game.
  if(!ready)return 0;
  uint32_t heldPad=0;if(pad>=0){OrbisPadData state={};int c=scePadReadState(pad,&state);uint32_t buttons=!c&&state.connected?state.buttons:0,rise=awaitRelease?0:buttons&~prior;heldPad=buttons;if(rise&8192)cancelled=true;if(rise&16)navigate(mode==2?-14:-1);if(rise&64)navigate(mode==2?14:1);if(rise&128)navigate(-1);if(rise&32)navigate(1);if(rise&16384)activate();if((rise&32768)&&mode==2&&secretLength)secret[--secretLength]=0;prior=buttons;}
  events.clear();hid.poll(input,events);if(awaitRelease){if(!heldPad&&!input.held())awaitRelease=false;events.clear();}for(unsigned n=0;n<events.count;n++){const auto&e=events.items[n];
   if((e.type==orbiscraft::KeyDown&&e.key==orbiscraft::Escape)||(e.type==orbiscraft::PointerDown&&e.button==1))cancelled=true;
   if(e.type==orbiscraft::KeyDown){if(e.key==orbiscraft::Enter)accepted=mode!=0;if(e.key==orbiscraft::Backspace&&mode==2&&secretLength)secret[--secretLength]=0;if(mode==1){if(e.key==orbiscraft::Up||e.key==orbiscraft::Left)navigate(-1);if(e.key==orbiscraft::Down||e.key==orbiscraft::Right)navigate(1);}}
   if(e.type==orbiscraft::Text&&mode==2&&e.codepoint>=32&&e.codepoint<=126&&secretLength<128)secret[secretLength++]=char(e.codepoint);
   if(e.type==orbiscraft::PointerDown&&e.button==0){if(mode==1&&e.x>=65&&e.x<1213&&e.y>=374&&e.y<581){int selected=int(e.y-374)/69;if(selected<3){selection=selected;activate();}}if(mode==2&&e.x>=65&&e.x<1185&&e.y>=292&&e.y<600){selection=int(e.y-292)/44*14+int(e.x-65)/80;if(selection<98)activate();}}
  }
  uint64_t now=sceKernelGetProcessTime();if(now>=nextDraw){int c=draw();if(c)return c;nextDraw=now+100000;}
  return 0;
 }
 int close(){
  events.clear();int first=hid.close(&events,&input);
  if(pad>=0){int c=scePadClose(pad);if(!c)pad=-1;else if(!first)first=c;}
  if(video>=0){int c=sceVideoOutClose(video);if(!c)video=-1;else if(!first)first=c;}
  // Never unmap/release memory while VideoOut may still own a registered buffer.
  if(video<0&&memory){int c=sceKernelMunmap(memory,bytes);if(!c){memory=nullptr;frames[0]=frames[1]=nullptr;}else if(!first)first=c;}
  if(video<0&&!memory&&allocated){int c=sceKernelReleaseDirectMemory(offset,bytes);if(!c)allocated=false;else if(!first)first=c;}
  if(font){free(font);font=nullptr;}ready=false;code.clear();uri.clear();message.clear();stage.clear();title.clear();detail.clear();for(auto&option:options)option.clear();eraseSecret();qrReady=false;memset(qr,0,sizeof(qr));mode=0;accepted=false;
  if(!first){cancelled=false;serial=0;current=0;prior=0;nextDraw=0;}
  return first;
 }
}screen;
static void failure(JNIEnv*env){if(!env->ExceptionCheck()){jclass type=env->FindClass("java/io/IOException");if(type){env->ThrowNew(type,"Native sign-in display/input unavailable; game launch stopped");env->DeleteLocalRef(type);}}}
static bool copy(JNIEnv*env,jstring source,std::string&out,size_t limit){
 if(!source||size_t(env->GetStringUTFLength(source))>limit){failure(env);return false;}
 const char*chars=env->GetStringUTFChars(source,nullptr);if(!chars)return false;out=chars;env->ReleaseStringUTFChars(source,chars);
 for(char&c:out)if((unsigned char)c<32)c=' ';return true;
}
static void JNICALL showCode(JNIEnv*env,jclass,jstring code,jstring uri,jstring message){
 if(!copy(env,code,screen.code,64)||!copy(env,uri,screen.uri,256)||!copy(env,message,screen.message,512))return;
 screen.mode=0;uint8_t temp[qrcodegen_BUFFER_LEN_FOR_VERSION(6)]={};screen.qrReady=qrcodegen_encodeText(screen.uri.c_str(),temp,screen.qr,qrcodegen_Ecc_MEDIUM,1,6,qrcodegen_Mask_AUTO,true);memset(temp,0,sizeof(temp));
 int c=screen.open();if(!c)c=screen.draw();if(c){screen.close();failure(env);}
}
static void JNICALL registrationNotice(JNIEnv*env,jclass,jstring name,jboolean third,jboolean remembered){if(!copy(env,name,screen.registration,96))return;screen.thirdParty=third;screen.remembered=remembered;}
static void JNICALL storageNotice(JNIEnv*env,jclass,jstring text){copy(env,text,screen.storage,256);}
static jboolean JNICALL cancelled(JNIEnv*env,jclass){int c=screen.poll();if(c){screen.cancelled=true;failure(env);}return screen.cancelled?JNI_TRUE:JNI_FALSE;}
static void JNICALL showStage(JNIEnv*env,jclass,jstring stage){
 const char*publicStage=nullptr;
 std::string value;if(copy(env,stage,value,256)){
  if(value=="Checking Xbox profile")publicStage="microsoft_authenticated";
  if(value=="Xbox Live authenticated")publicStage="xbox_authenticated";
  if(value=="XSTS authenticated")publicStage="xsts_authenticated";
  if(value=="Minecraft Services authenticated")publicStage="minecraft_authenticated";
  if(value=="Java Edition ownership verified")publicStage="java_ownership_and_profile_verified";
 }
 if(publicStage){char path[192];snprintf(path,sizeof(path),"/data/ps4java/launcher/v1/auth-stages-2.27-%d.jsonl",(int)getpid());FILE*f=fopen(path,"ab");if(f){fprintf(f,"{\"stage\":\"%s\",\"unixTime\":%lld}\n",publicStage,(long long)time(nullptr));fclose(f);}}

 if(!copy(env,stage,screen.stage,256))return;screen.mode=0;int c=screen.open();if(!c)c=screen.draw();if(c){screen.close();failure(env);}
}
static bool interact(JNIEnv*env){int c=screen.open();screen.accepted=false;screen.cancelled=false;screen.awaitRelease=true;screen.prior=0;screen.nextDraw=0;if(!c)c=screen.draw();while(!c&&!screen.accepted&&!screen.cancelled){c=screen.poll();sceKernelUsleep(16000);}if(c){screen.close();failure(env);return false;}return screen.accepted&&!screen.cancelled;}
static jint JNICALL choose(JNIEnv*env,jclass,jstring title,jstring detail,jstring a,jstring b,jstring c){
 if(!copy(env,title,screen.title,96)||!copy(env,detail,screen.detail,450)||!copy(env,a,screen.options[0],96)||!copy(env,b,screen.options[1],96)||!copy(env,c,screen.options[2],96))return -1;
 screen.mode=1;screen.selection=screen.title.find("THIRD-PARTY")!=std::string::npos?1:0;bool accepted=interact(env);int result=accepted?screen.selection:-1;screen.mode=0;screen.accepted=false;screen.cancelled=false;return result;
}
static jcharArray JNICALL password(JNIEnv*env,jclass,jboolean creating){
 screen.mode=2;screen.selection=0;screen.title=creating?"Create local vault password":"Enter local vault password (or repeat to confirm)";screen.eraseSecret();
 bool accepted=interact(env);jcharArray result=nullptr;
 if(accepted){jchar value[128]={};for(int n=0;n<screen.secretLength;n++)value[n]=(unsigned char)screen.secret[n];result=env->NewCharArray(screen.secretLength);if(result)env->SetCharArrayRegion(result,0,screen.secretLength,value);volatile jchar*p=value;for(int n=0;n<128;n++)p[n]=0;}
 screen.eraseSecret();screen.mode=0;screen.accepted=false;screen.cancelled=false;return result;
}
static jint JNICALL finish(JNIEnv*,jclass){return screen.close();}
static jint JNICALL abortToLauncher(JNIEnv*,jclass){int c=screen.close();return c?c:orbiscraft_auth_abort_launcher();}
}
extern "C" int orbiscraft_auth_register(JNIEnv*env){
 if(!env)return EINVAL;
 jclass type=env->FindClass("org/ps4java/auth/NativeAccountUi");if(!type||env->ExceptionCheck())return ENOENT;
 JNINativeMethod methods[]={
  {const_cast<char*>("registrationNotice"),const_cast<char*>("(Ljava/lang/String;ZZ)V"),(void*)registrationNotice},
  {const_cast<char*>("showCode"),const_cast<char*>("(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V"),(void*)showCode},
  {const_cast<char*>("cancelled"),const_cast<char*>("()Z"),(void*)cancelled},
  {const_cast<char*>("showStage"),const_cast<char*>("(Ljava/lang/String;)V"),(void*)showStage},
  {const_cast<char*>("finish"),const_cast<char*>("()I"),(void*)finish}
  ,{const_cast<char*>("choose"),const_cast<char*>("(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I"),(void*)choose}
  ,{const_cast<char*>("storageNotice"),const_cast<char*>("(Ljava/lang/String;)V"),(void*)storageNotice}
  ,{const_cast<char*>("password"),const_cast<char*>("(Z)[C"),(void*)password}
  ,{const_cast<char*>("abortToLauncher"),const_cast<char*>("()I"),(void*)abortToLauncher}
 };
 int c=env->RegisterNatives(type,methods,sizeof(methods)/sizeof(methods[0]));env->DeleteLocalRef(type);return c;
}
extern "C" int orbiscraft_auth_close(void){return screen.close();}
