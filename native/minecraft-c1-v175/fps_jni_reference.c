#include <jni.h>
#include <string.h>
#include "fps.h"
int ps4java_runtime_overlay(void){return 2;}
JNIEXPORT jstring JNICALL Java_FpsGpuReference_feed(JNIEnv* e,jclass c){
 (void)c;uint64_t now=1000000;ps4java_fps_frame(now);for(int i=0;i<599;i++){now+=16667;ps4java_fps_frame(now);}now+=1000000;ps4java_fps_frame(now);
 FILE* f=tmpfile();if(!f)return NULL;ps4java_fps_json(f);rewind(f);char text[1024]={0};fread(text,1,sizeof(text)-1,f);fclose(f);return (*e)->NewStringUTF(e,text);
}
JNIEXPORT void JNICALL Java_FpsGpuReference_toggle(JNIEnv* e,jclass c,jboolean down){(void)e;(void)c;ps4java_fps_toggle(down);}
JNIEXPORT void JNICALL Java_FpsGpuReference_draw(JNIEnv* e,jclass c,jlongArray pointers,jint w,jint h){
 (void)c;if((*e)->GetArrayLength(e,pointers)!=12)return;jlong raw[12];(*e)->GetLongArrayRegion(e,pointers,0,12,raw);if((*e)->ExceptionCheck(e))return;
 Ps4JavaCursorGl g;_Static_assert(sizeof(g)==sizeof(raw),"GL table ABI");memcpy(&g,raw,sizeof(g));ps4java_fps_draw(&g,w,h);
}
