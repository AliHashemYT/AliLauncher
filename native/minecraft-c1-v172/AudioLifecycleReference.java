import java.lang.reflect.*;
import java.nio.*;
import org.lwjgl.openal.*;
import static org.lwjgl.openal.AL10.*;
import static org.lwjgl.openal.ALC10.*;
import static org.lwjgl.system.MemoryUtil.*;
/** Real source-built mixer with injected typed AudioOut responses on host. */
final class OpenALReferenceDriver {
 private static native String snapshot();
 public static void main(String[] args)throws Exception{
  ALC.create();ALC.destroy(); // exactly the state left by the old startup probe
  Class<?> bridge=Class.forName("org.ps4java.launch.RealMinecraftStart");Method open=bridge.getDeclaredMethod("openAudioProvider",ClassLoader.class);open.setAccessible(true);
  AutoCloseable scope=(AutoCloseable)open.invoke(null,ClassLoader.getSystemClassLoader());
  long device=0,context=0;int source=0,buffer=0;ShortBuffer samples=null;
  try {
   if(!(ALC.getFunctionProvider() instanceof OrbisOpenALLibrary))throw new AssertionError("persistent Orbis provider missing");
   device=alcOpenDevice((ByteBuffer)null);if(device==0)throw new AssertionError("default playback device");
   ALCCapabilities dc=ALC.createCapabilities(device);context=alcCreateContext(device,(IntBuffer)null);
   if(context==0||!alcMakeContextCurrent(context))throw new AssertionError("native mixer context");AL.createCapabilities(dc);
   samples=memAllocShort(4096);for(int i=0;i<4096;i++)samples.put(i,(short)(Math.sin(i*6.283185307179586*440/48000)*4096));
   buffer=alGenBuffers();alBufferData(buffer,AL_FORMAT_MONO16,samples,48000);source=alGenSources();alSourcei(source,AL_BUFFER,buffer);alSourcei(source,AL_LOOPING,1);alSourcePlay(source);Thread.sleep(250);
   if(alGetError()!=AL_NO_ERROR||alGetSourcei(source,AL_SOURCE_STATE)!=AL_PLAYING)throw new AssertionError("real playing source");
  }finally{
   if(source!=0){alSourceStop(source);alDeleteSources(source);}if(buffer!=0)alDeleteBuffers(buffer);if(samples!=null)memFree(samples);
   AL.setCurrentProcess(null);if(context!=0){alcMakeContextCurrent(0);alcDestroyContext(context);}ALC.setCapabilities(null);if(device!=0&&!alcCloseDevice(device))throw new AssertionError("device close");scope.close();
  }
  try{ALC.getFunctionProvider();throw new AssertionError("provider leak");}catch(IllegalStateException expected){}
  System.out.println("AUDIO_LIFETIME_REAL_MIXER_HOST_PASS");System.out.println("DRIVER "+snapshot());
 }
}
