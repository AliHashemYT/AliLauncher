package org.lwjgl.openal;
import java.nio.ByteBuffer;
import org.lwjgl.system.*;
import static org.lwjgl.system.MemoryUtil.*;

/** Process-lifetime static OpenAL Soft function provider. */
public final class OrbisOpenALLibrary extends SharedLibrary.Default implements FunctionProviderLocal {
    static { System.loadLibrary("lwjgl_openal"); }
    private static native long moduleHandle();
    private static native long lookup(long token,long device,long name);
    private boolean closed;
    private OrbisOpenALLibrary() { super("openal-orbis",moduleHandle()); }
    public static OrbisOpenALLibrary open() { return new OrbisOpenALLibrary(); }
    public String getPath() { return null; }
    public long getFunctionAddress(ByteBuffer name) { return getFunctionAddress(0,name); }
    public long getFunctionAddress(long device,ByteBuffer name) {
        if(closed || name==null || !name.isDirect() || !name.hasRemaining())return 0;
        // Native scanning cannot exceed the Java buffer's remaining bytes.
        int length=0;while(length<name.remaining() && length<128 && name.get(name.position()+length)!=0)++length;
        if(length==name.remaining() || length==128)return 0;
        return lookup(address(),device,memAddress(name));
    }
    public void free() { closed=true; }
}
