/* AliLauncher by AliHashemYT. Explicit static scopes for native Orbis.
 * This is an adapter for authentic LWJGL, not a replacement SDL/Vulkan API. */
package org.lwjgl.system.orbis;
import org.lwjgl.system.SharedLibrary;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
public final class OrbisLibrary implements SharedLibrary {
    private final String name;
    private final long scope;
    private volatile boolean closed;
    private OrbisLibrary(String name){this.name=name;scope=nopen(name);if(scope==0)throw new UnsatisfiedLinkError("Unavailable Orbis native scope: "+name);}
    public static SharedLibrary open(String module,String name){
        if("org.lwjgl.sdl".equals(module)&&("SDL3".equals(name)||"libSDL3.so".equals(name)))return new OrbisLibrary("SDL3");
        if("org.lwjgl.vulkan".equals(module)&&("vulkan".equals(name)||"libvulkan.so".equals(name)||"libvulkan.so.1".equals(name)))return new OrbisLibrary("vulkan");
        throw new UnsatisfiedLinkError("Unported Orbis native library: "+module+" / "+name);
    }
    @Override public String getName(){return name;}
    @Override public String getPath(){return null;} // Static image scope, no desktop DLL path.
    @Override public long address(){if(closed)throw new IllegalStateException("Orbis scope is closed");return scope;}
    @Override public long getFunctionAddress(ByteBuffer encoded){
        if(closed)throw new IllegalStateException("Orbis scope is closed");
        ByteBuffer bytes=encoded.duplicate();int count=0;
        while(bytes.hasRemaining()&&bytes.get()!=0)count++;
        if(count==0||count>255)return 0;
        byte[] ascii=new byte[count];bytes=encoded.duplicate();bytes.get(ascii);
        for(byte c:ascii)if(c<=0||c>127)return 0;
        return nfind(scope,new String(ascii,StandardCharsets.US_ASCII));
    }
    @Override public void free(){closed=true;} // The process owns statically linked code.
    private static native long nopen(String name);
    private static native long nfind(long scope,String symbol);
    public static native int nstat(int which);
}
