package org.lwjgl.openal;
import org.lwjgl.LWJGLException;
/** Legacy context lifecycle only. All AL sample/source operations stay in genuine parent OpenAL3. */
public final class AL {
 static ALCdevice device;static ALCcontext context;private static boolean created;
 private AL(){}public static synchronized boolean isCreated(){return created;}
 public static void create()throws LWJGLException{create(null,44100,60,false);}
 public static void create(String arguments,int frequency,int refresh,boolean sync)throws LWJGLException{create(arguments,frequency,refresh,sync,true);}
 public static synchronized void create(String arguments,int frequency,int refresh,boolean sync,boolean openDevice)throws LWJGLException{
  if(created)throw new IllegalStateException("OpenAL already created");if(!openDevice)throw new LWJGLException("Legacy OpenAL initialization without an owned device is unsupported");
  try{device=ALC10.alcOpenDevice(arguments);if(device==null)throw new LWJGLException("OpenAL Soft failed to open the playback device");context=ALC10.alcCreateContext(device,frequency==-1?null:ALCcontext.createAttributeList(frequency,refresh,sync?1:0));if(context==null)throw new LWJGLException("OpenAL context creation failed, ALC error="+ALC10.alcGetError(device));if(ALC10.alcMakeContextCurrent(context)!=ALC10.ALC_TRUE)throw new LWJGLException("Cannot activate OpenAL context");created=true;}
  catch(Throwable failure){try{destroy();}catch(Throwable cleanup){failure.addSuppressed(cleanup);}if(failure instanceof LWJGLException)throw(LWJGLException)failure;throw new LWJGLException("Legacy OpenAL initialization failed",failure);}
 }
 public static synchronized void destroy(){if(context!=null){ALC10.alcMakeContextCurrent(null);ALC10.alcDestroyContext(context);context=null;}if(device!=null){if(!ALC10.alcCloseDevice(device))throw new IllegalStateException("OpenAL playback device failed to close");device=null;}created=false;}
 public static ALCcontext getContext(){return context;}public static ALCdevice getDevice(){return device;}
}
