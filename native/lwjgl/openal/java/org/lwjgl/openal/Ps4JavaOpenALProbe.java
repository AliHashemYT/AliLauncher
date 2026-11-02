package org.lwjgl.openal;

import java.io.File;
import java.nio.ByteBuffer;
import java.nio.IntBuffer;
import java.nio.ShortBuffer;
import org.lwjgl.system.*;
import static org.lwjgl.system.MemoryUtil.*;
import static org.lwjgl.openal.AL10.*;
import static org.lwjgl.openal.ALC10.*;
import static org.lwjgl.openal.ALC11.*;

/** Actual LWJGL AL/ALC calls. Results name observed operations, never a mask. */
public final class Ps4JavaOpenALProbe {
    private static int checks;
    private static void require(boolean value,String stage) { ++checks;if(!value)throw new AssertionError(stage); }
    private static void origin(Class<?> type,String jar) throws Exception {
        require(type.getClassLoader()==ClassLoader.getSystemClassLoader() && type.getProtectionDomain().getCodeSource().getLocation().toURI().equals(new File(jar).toURI()),"class origin "+type.getName());
    }
    public static String run(String coreJar,String audioJar) throws Exception {
        checks=0;
        require(Platform.get()==Platform.ORBIS && "Orbis".equals(System.getProperty("os.name")),"explicit Orbis platform");
        origin(ThreadLocalUtil.class,coreJar);origin(ALC.class,audioJar);origin(AL10.class,audioJar);
        OrbisOpenALLibrary isolated=OrbisOpenALLibrary.open();
        try {
            require(isolated.getFunctionAddress("alcOpenDevice")!=0 && isolated.getFunctionAddress("alGetProcAddress")!=0,"real core proc addresses");
            require(isolated.getFunctionAddress("alNoSuchProjectFunction")==0 && isolated.getFunctionAddress("dlopen")==0 && isolated.getFunctionAddress("al bad")==0,"unknown/non-AL/malformed names rejected");
            require(isolated.getFunctionAddress(ByteBuffer.allocate(16))==0,"heap name rejected");
            ByteBuffer unterminated=memAlloc(4);try {for(int i=0;i<4;++i)unterminated.put(i,(byte)'a');require(isolated.getFunctionAddress(unterminated)==0,"unterminated buffer bounded");}finally{memFree(unterminated);}
        } finally {isolated.free();}
        require(isolated.getFunctionAddress("alcOpenDevice")==0,"closed provider rejects lookup");
        if(Configuration.OPENAL_EXPLICIT_INIT.get(false))ALC.create();
        FunctionProviderLocal provider=ALC.getFunctionProvider();require(provider instanceof OrbisOpenALLibrary,"actual Orbis provider selected");
        long device=0,context=0;int buffer=0,source=0;ShortBuffer samples=null;
        boolean releasedSource=false,releasedBuffer=false,releasedContext=false,releasedDevice=false;
        String vendor="",version="";int rate=0;
        try {
            device=alcOpenDevice("PS4 AudioOut (SYSTEM MAIN)");require(device!=0,"real registered playback device");
            ALCCapabilities deviceCaps=ALC.createCapabilities(device);require(deviceCaps.OpenALC10 && deviceCaps.OpenALC11,"ALC core capabilities from genuine functions");
            require(alcGetString(device,ALC_ALL_DEVICES_SPECIFIER).contains("PS4 AudioOut (SYSTEM MAIN)"),"actual backend identity");
            require(alcOpenDevice("Unknown PS4 output")==0,"unsupported device rejected");
            context=alcCreateContext(device,(IntBuffer)null);require(context!=0 && alcMakeContextCurrent(context),"context created and current");
            ALCapabilities caps=AL.createCapabilities(deviceCaps);require(caps.OpenAL10 && caps.OpenAL11,"AL core capabilities from real context");
            vendor=alGetString(AL_VENDOR);version=alGetString(AL_VERSION);
            require(vendor!=null && version!=null && version.contains("ALSOFT 1.24.3"),"pinned OpenAL Soft version");
            rate=alcGetInteger(device,ALC_FREQUENCY);require(rate==48000,"native fixed rate");
            samples=memAllocShort(1536);for(int i=0;i<samples.capacity();++i)samples.put(i,(short)(Math.sin(6.283185307179586*220*i/48000)*2048));
            buffer=alGenBuffers();require(buffer!=0 && alIsBuffer(buffer),"buffer generated");
            alBufferData(buffer,AL_FORMAT_MONO16,samples,48000);
            require(alGetBufferi(buffer,AL_FREQUENCY)==48000 && alGetBufferi(buffer,AL_CHANNELS)==1 && alGetBufferi(buffer,AL_BITS)==16 && alGetBufferi(buffer,AL_SIZE)==3072,"actual uploaded PCM metadata");
            source=alGenSources();require(source!=0 && alIsSource(source),"source generated");
            alSourcei(source,AL_BUFFER,buffer);alSourcei(source,AL_LOOPING,AL_TRUE);alSourcePlay(source);
            require(alGetSourcei(source,AL_SOURCE_STATE)==AL_PLAYING && alGetError()==AL_NO_ERROR,"real source playback starts");
            Thread.sleep(150);
            require(alGetSourcei(source,AL_SOURCE_STATE)==AL_PLAYING,"looping source remains active");
            alSourcePause(source);require(alGetSourcei(source,AL_SOURCE_STATE)==AL_PAUSED,"source pause");
            alSourcePlay(source);require(alGetSourcei(source,AL_SOURCE_STATE)==AL_PLAYING,"source resume");
            Thread.sleep(50);alSourceStop(source);require(alGetSourcei(source,AL_SOURCE_STATE)==AL_STOPPED,"source stop");
            require(alGetError()==AL_NO_ERROR,"AL operations returned no error");
        } finally {
            if(source!=0){alSourceStop(source);alSourcei(source,AL_BUFFER,0);alDeleteSources(source);releasedSource=!alIsSource(source);}
            if(buffer!=0){alDeleteBuffers(buffer);releasedBuffer=!alIsBuffer(buffer);}
            if(samples!=null)memFree(samples);
            AL.setCurrentProcess(null);
            if(context!=0){require(alcMakeContextCurrent(0),"context cleared");alcDestroyContext(context);releasedContext=alcGetCurrentContext()==0;}
            ALC.setCapabilities(null);
            if(device!=0)releasedDevice=alcCloseDevice(device);
            ALC.destroy();
        }
        require(releasedSource && releasedBuffer && releasedContext && releasedDevice,"source/buffer/context/device cleanup");
        boolean unloaded=false;try{ALC.getFunctionProvider();}catch(IllegalStateException expected){unloaded=true;}
        require(unloaded && provider.getFunctionAddress("alcOpenDevice")==0,"provider released after ALC destroy");
        return "{\"status\":\"passed_actual_lwjgl_openal_calls\",\"checks\":"+checks+",\"sourceStarted\":true,\"sourcePauseResumeVerified\":true,\"sourceReleased\":"+releasedSource+",\"bufferReleased\":"+releasedBuffer+",\"contextReleased\":"+releasedContext+",\"deviceReleased\":"+releasedDevice+",\"rate\":"+rate+",\"consoleTested\":false,\"audioOutPcmSubmitted\":false,\"audibleToneConfirmed\":false}";
    }
}
