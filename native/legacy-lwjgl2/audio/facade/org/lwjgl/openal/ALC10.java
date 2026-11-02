package org.lwjgl.openal;
import java.nio.IntBuffer;
import java.util.HashMap;
import org.ps4java.legacy.LegacyAudio;
public final class ALC10 {
 static final HashMap<Long,ALCdevice>devices=new HashMap<>();static final HashMap<Long,ALCcontext>contexts=new HashMap<>();
 public static final int ALC_INVALID=0,ALC_FALSE=0,ALC_TRUE=1,ALC_NO_ERROR=0,ALC_MAJOR_VERSION=4096,ALC_MINOR_VERSION=4097,ALC_ATTRIBUTES_SIZE=4098,ALC_ALL_ATTRIBUTES=4099,ALC_DEFAULT_DEVICE_SPECIFIER=4100,ALC_DEVICE_SPECIFIER=4101,ALC_EXTENSIONS=4102,ALC_FREQUENCY=4103,ALC_REFRESH=4104,ALC_SYNC=4105,ALC_INVALID_DEVICE=40961,ALC_INVALID_CONTEXT=40962,ALC_INVALID_ENUM=40963,ALC_INVALID_VALUE=40964,ALC_OUT_OF_MEMORY=40965;
 public ALC10(){}
 static long getDevice(ALCdevice d){if(d==null)return 0;if(!d.isValid())throw new IllegalStateException("OpenAL device is closed");return d.device;}static long getContext(ALCcontext c){if(c==null)return 0;if(!c.isValid())throw new IllegalStateException("OpenAL context is destroyed");return c.context;}
 static synchronized ALCdevice device(long p){if(p==0)return null;return devices.computeIfAbsent(p,ALCdevice::new);}static synchronized ALCcontext context(long p){if(p==0)return null;return contexts.computeIfAbsent(p,ALCcontext::new);}
 public static String alcGetString(ALCdevice d,int p){return LegacyAudio.string(getDevice(d),p);}public static void alcGetInteger(ALCdevice d,int p,IntBuffer b){LegacyAudio.integers(getDevice(d),p,b);}
 public static synchronized ALCdevice alcOpenDevice(String name){return device(LegacyAudio.open(name));}public static synchronized boolean alcCloseDevice(ALCdevice d){boolean b=LegacyAudio.close(getDevice(d));if(b){devices.remove(d.device);d.setInvalid();}return b;}
 public static synchronized ALCcontext alcCreateContext(ALCdevice d,IntBuffer attrs){return context(LegacyAudio.context(getDevice(d),attrs));}public static int alcMakeContextCurrent(ALCcontext c){return LegacyAudio.current(getContext(c))?ALC_TRUE:ALC_FALSE;}
 public static void alcProcessContext(ALCcontext c){LegacyAudio.process(getContext(c));}public static synchronized ALCcontext alcGetCurrentContext(){return context(LegacyAudio.current());}public static synchronized ALCdevice alcGetContextsDevice(ALCcontext c){return device(LegacyAudio.device(getContext(c)));}public static void alcSuspendContext(ALCcontext c){LegacyAudio.suspend(getContext(c));}
 public static synchronized void alcDestroyContext(ALCcontext c){if(c==null)return;LegacyAudio.destroy(getContext(c));contexts.remove(c.context);c.setInvalid();}
 public static int alcGetError(ALCdevice d){return LegacyAudio.error(getDevice(d));}public static boolean alcIsExtensionPresent(ALCdevice d,String s){return LegacyAudio.extension(getDevice(d),s);}public static int alcGetEnumValue(ALCdevice d,String s){return LegacyAudio.enumValue(getDevice(d),s);}
}
