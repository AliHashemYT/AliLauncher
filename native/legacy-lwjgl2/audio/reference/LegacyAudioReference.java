package org.ps4java.legacy;
import java.net.*;
import java.nio.file.*;
import java.lang.reflect.*;
import org.lwjgl.openal.*;
public final class LegacyAudioReference {
 public static void main(String[]args)throws Exception{
  URLClassLoader child=new URLClassLoader(new URL[]{Path.of(args[0]).toUri().toURL(),Path.of(args[1]).toUri().toURL()},LegacyAudioReference.class.getClassLoader()){
   protected Class<?>loadClass(String n,boolean resolve)throws ClassNotFoundException{synchronized(getClassLoadingLock(n)){Class<?>c=findLoadedClass(n);if(c==null&&n.startsWith("org.lwjgl."))try{c=findClass(n);}catch(ClassNotFoundException e){}if(c==null)c=super.loadClass(n,false);if(resolve)resolveClass(c);return c;}}
  };
  Class<?> al=child.loadClass("org.lwjgl.openal.AL");try{al.getMethod("create").invoke(null);if(!(boolean)al.getMethod("isCreated").invoke(null))throw new AssertionError("Legacy AL not created");Object device=al.getMethod("getDevice").invoke(null),context=al.getMethod("getContext").invoke(null);if(device==null||context==null)throw new AssertionError("No real ALC handles");int buffer=AL10.alGenBuffers(),source=AL10.alGenSources();try{java.nio.ShortBuffer samples=java.nio.ByteBuffer.allocateDirect(960*2).order(java.nio.ByteOrder.nativeOrder()).asShortBuffer();for(int i=0;i<960;i++)samples.put((short)(Math.sin(i*Math.PI*2*440/48000)*100));samples.flip();AL10.alBufferData(buffer,AL10.AL_FORMAT_MONO16,samples,48000);AL10.alSourcei(source,AL10.AL_BUFFER,buffer);AL10.alSourcePlay(source);int state=AL10.alGetSourcei(source,AL10.AL_SOURCE_STATE),error=AL10.alGetError();if(state!=AL10.AL_PLAYING||error!=AL10.AL_NO_ERROR)throw new AssertionError("OpenAL playback error="+error+" state="+state);AL10.alSourceStop(source);}finally{AL10.alDeleteSources(source);AL10.alDeleteBuffers(buffer);}System.out.println("ORBIS_LEGACY_AUDIO_REFERENCE_PASS actualOpenAL=true childLifecycle=true sourcePlaybackState=true physicalPS4Audio=false audibleNotClaimed=true");}
  finally{al.getMethod("destroy").invoke(null);child.close();}
 }
}
