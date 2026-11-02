package org.ps4java.legacy;
import java.nio.*;
import java.util.concurrent.ConcurrentHashMap;
import org.lwjgl.openal.*;
/** Parent-loaded OpenAL3 routing to the preserved native OpenAL Soft / AudioOut implementation. */
public final class LegacyAudio {
 private static final ConcurrentHashMap<Long,ALCCapabilities> capabilities=new ConcurrentHashMap<>();
 private LegacyAudio(){}
 public static long open(String name){long d=ALC10.alcOpenDevice(name);if(d!=0)capabilities.put(d,ALC.createCapabilities(d));return d;}
 public static boolean close(long d){boolean ok=ALC10.alcCloseDevice(d);if(ok)capabilities.remove(d);return ok;}
 public static long context(long d,IntBuffer attrs){return ALC10.alcCreateContext(d,attrs);}
 public static boolean current(long c){boolean ok=ALC10.alcMakeContextCurrent(c);if(ok&&c!=0){long d=ALC10.alcGetContextsDevice(c);ALCCapabilities caps=capabilities.get(d);if(caps==null){caps=ALC.createCapabilities(d);capabilities.put(d,caps);}AL.createCapabilities(caps);}return ok;}
 public static long current(){return ALC10.alcGetCurrentContext();}public static long device(long c){return ALC10.alcGetContextsDevice(c);}
 public static void process(long c){ALC10.alcProcessContext(c);}public static void suspend(long c){ALC10.alcSuspendContext(c);}public static void destroy(long c){ALC10.alcDestroyContext(c);}
 public static String string(long d,int p){return ALC10.alcGetString(d,p);}public static void integers(long d,int p,IntBuffer out){ALC10.alcGetIntegerv(d,p,out);}public static int error(long d){return ALC10.alcGetError(d);}public static boolean extension(long d,String s){return ALC10.alcIsExtensionPresent(d,s);}public static int enumValue(long d,String s){return ALC10.alcGetEnumValue(d,s);}
 public static long captureOpen(String s,int hz,int format,int count){return ALC11.alcCaptureOpenDevice(s,hz,format,count);}public static boolean captureClose(long d){return ALC11.alcCaptureCloseDevice(d);}public static void captureStart(long d){ALC11.alcCaptureStart(d);}public static void captureStop(long d){ALC11.alcCaptureStop(d);}public static void captureSamples(long d,ByteBuffer data,int count){ALC11.alcCaptureSamples(d,data,count);}
}
