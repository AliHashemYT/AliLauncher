#include <jni.h>
#include <string.h>
#include "cursor.h"
JNIEXPORT jint JNICALL Java_CursorGpuReferenceV2_draw(JNIEnv* e,jclass c,jlongArray addresses,jint ww,jint wh,jint fw,jint fh,jdouble x,jdouble y,jboolean visible){
 (void)c;if((*e)->GetArrayLength(e,addresses)!=12)return -22;
 jlong raw[12];(*e)->GetLongArrayRegion(e,addresses,0,12,raw);if((*e)->ExceptionCheck(e))return -22;
 Ps4JavaCursorGl g;_Static_assert(sizeof(g)==sizeof(raw),"64-bit GL function pointer ABI");memcpy(&g,raw,sizeof(g));return ps4java_cursor_draw(&g,ww,wh,fw,fh,x,y,visible);
}
