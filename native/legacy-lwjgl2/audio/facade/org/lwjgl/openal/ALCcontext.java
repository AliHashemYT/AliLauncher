package org.lwjgl.openal;
import java.nio.*;
public final class ALCcontext {
 final long context;private volatile boolean valid=true;
 ALCcontext(long c){context=c;}public boolean isValid(){return valid;}void setInvalid(){valid=false;}
 public boolean equals(Object other){return other instanceof ALCcontext&&context==((ALCcontext)other).context;}public int hashCode(){return Long.hashCode(context);}
 static IntBuffer createAttributeList(int frequency,int refresh,int sync){IntBuffer b=ByteBuffer.allocateDirect(28).order(ByteOrder.nativeOrder()).asIntBuffer();b.put(new int[]{ALC10.ALC_FREQUENCY,frequency,ALC10.ALC_REFRESH,refresh,ALC10.ALC_SYNC,sync,0}).flip();return b;}
}
