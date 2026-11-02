package org.lwjgl.openal;
import java.nio.ByteBuffer;
import org.ps4java.legacy.LegacyAudio;
public final class ALC11 {
 public static final int ALC_DEFAULT_ALL_DEVICES_SPECIFIER=4114,ALC_ALL_DEVICES_SPECIFIER=4115,ALC_CAPTURE_DEVICE_SPECIFIER=784,ALC_CAPTURE_DEFAULT_DEVICE_SPECIFIER=785,ALC_CAPTURE_SAMPLES=786,ALC_MONO_SOURCES=4112,ALC_STEREO_SOURCES=4113;
 public ALC11(){}
 public static ALCdevice alcCaptureOpenDevice(String name,int hz,int format,int count){return ALC10.device(LegacyAudio.captureOpen(name,hz,format,count));}
 public static boolean alcCaptureCloseDevice(ALCdevice d){boolean ok=LegacyAudio.captureClose(ALC10.getDevice(d));if(ok){synchronized(ALC10.class){ALC10.devices.remove(d.device);}d.setInvalid();}return ok;}
 public static void alcCaptureStart(ALCdevice d){LegacyAudio.captureStart(ALC10.getDevice(d));}public static void alcCaptureStop(ALCdevice d){LegacyAudio.captureStop(ALC10.getDevice(d));}public static void alcCaptureSamples(ALCdevice d,ByteBuffer out,int samples){LegacyAudio.captureSamples(ALC10.getDevice(d),out,samples);}
}
