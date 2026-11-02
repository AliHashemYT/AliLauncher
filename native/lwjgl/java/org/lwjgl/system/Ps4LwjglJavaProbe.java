package org.lwjgl.system;

import java.io.File;
import java.nio.ByteBuffer;
import java.util.Arrays;
import org.lwjgl.Version;
import static org.lwjgl.system.MemoryUtil.*;
import static org.lwjgl.system.libc.LibCString.*;
import static org.lwjgl.system.jni.JNINativeInterface.*;

/** Actual 3.3.1 Java classes and native wrappers; no replacement memory classes. */
public final class Ps4LwjglJavaProbe {
    private static void require(boolean value) { if (!value) throw new AssertionError("LWJGL core probe"); }
    public static int runCore(String expectedJar) throws Exception {
        require(Version.VERSION_MAJOR==3 && Version.VERSION_MINOR==3 && Version.VERSION_REVISION==1);
        require("Orbis".equals(System.getProperty("os.name")) && Platform.get()==Platform.ORBIS);
        require("amd64".equals(System.getProperty("os.arch")) && MemoryAccessJNI.getPointerSize()==8);
        int mask=1;
        java.net.URI expected=new File(expectedJar).toURI();
        for (Class<?> cls:new Class<?>[]{Platform.class,Library.class,MemoryAccessJNI.class,MemoryUtil.class,JNI.class})
            require(cls.getClassLoader()==ClassLoader.getSystemClassLoader() &&
                cls.getProtectionDomain().getCodeSource().getLocation().toURI().equals(expected));
        require("system".equals(Configuration.MEMORY_ALLOCATOR.get()));
        ByteBuffer allocated=memCalloc(64);
        try {
            for(int i=0;i<64;i++)require(allocated.get(i)==0);
            for(int i=0;i<64;i++)allocated.put(i,(byte)(i^0x65));
            ByteBuffer resized=memRealloc(allocated,4096);
            require(resized!=null);allocated=resized;
            for(int i=0;i<64;i++)require(allocated.get(i)==(byte)(i^0x65));mask|=2;
            long p=memAddress(allocated);require(p!=0 && allocated.isDirect());
            MemoryAccessJNI.nputByte(p,(byte)-91);require(MemoryAccessJNI.ngetByte(p)==-91);
            MemoryAccessJNI.nputShort(p+8,(short)-19311);require(MemoryAccessJNI.ngetShort(p+8)==-19311);
            MemoryAccessJNI.nputInt(p+16,-123456789);require(MemoryAccessJNI.ngetInt(p+16)==-123456789);
            MemoryAccessJNI.nputLong(p+24,-7123456789012345678L);require(MemoryAccessJNI.ngetLong(p+24)==-7123456789012345678L);
            MemoryAccessJNI.nputFloat(p+32,-13.25f);require(MemoryAccessJNI.ngetFloat(p+32)==-13.25f);
            MemoryAccessJNI.nputDouble(p+40,123456.125);require(MemoryAccessJNI.ngetDouble(p+40)==123456.125);
            MemoryAccessJNI.nputAddress(p+48,p);require(MemoryAccessJNI.ngetAddress(p+48)==p);mask|=4;
            for(int i=0;i<16;i++)allocated.put(i,(byte)i);
            nmemmove(p+4,p,16);for(int i=0;i<16;i++)require(allocated.get(i+4)==i);
            byte[] a={31,-11,99,127,-128,0},copy=new byte[a.length];
            nmemcpy(copy,a,a.length);require(Arrays.equals(a,copy));
            nmemset(copy,0x49,copy.length);for(byte value:copy)require(value==0x49);mask|=8;
            long invoked=JNI.invokePP(137,MemoryAccessJNI.malloc);require(invoked!=0);
            try {MemoryAccessJNI.nputInt(invoked,78123);require(MemoryAccessJNI.ngetInt(invoked)==78123);}
            finally {JNI.invokePV(invoked,MemoryAccessJNI.free);}mask|=16;
        } finally {memFree(allocated);}
        long aligned=nmemAlignedAlloc(64,137);
        try {require(aligned!=0 && (aligned&63)==0);}finally {nmemAlignedFree(aligned);}mask|=32;
        Object original=new Object();long reference=NewGlobalRef(original);
        try {require(reference!=0 && memGlobalRefToObject(reference)==original);}finally {DeleteGlobalRef(reference);}mask|=64;
        require(GetVersion()>=JNI_VERSION_1_8);mask|=128;
        require(mask==255);return mask;
    }
}
