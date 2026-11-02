package org.ps4java.launch;
import java.nio.*;
/** Raw-bit correctness plus timed direct-buffer writes; no target speed claim. */
public final class FloatBitsProbe {
    private static volatile long sink;
    private static volatile long lastRaw, lastBuffer, lastSum;
    private static volatile int lastCount;
    public static long lastRawBitRoundtripNs(){return lastRaw;}
    public static long lastDirectBufferPutFloatNs(){return lastBuffer;}
    public static long lastChecksum(){return lastSum;}
    public static int lastChecks(){return lastCount;}
    public static int run() {
        lastRaw=lastBuffer=lastSum=0;lastCount=0;int checks=0;
        int[] floats={0,0x80000000,1,0x7fffff,0x80000001,0x3f800000,0xbf800000,0x7f800000,0xff800000,0x7fc01234,0xffc05678,0x7fa00001};
        for(int bits:floats){float value=Float.intBitsToFloat(bits);int actual=Float.floatToRawIntBits(value);if(actual!=bits)throw new AssertionError("float raw"+Integer.toHexString(bits));++checks;if(Float.isNaN(value)&&Float.floatToIntBits(value)!=0x7fc00000)throw new AssertionError("float canonical");++checks;}
        long[] doubles={0,0x8000000000000000L,1,0xfffffffffffffL,0x8000000000000001L,0x3ff0000000000000L,0xbff0000000000000L,0x7ff0000000000000L,0xfff0000000000000L,0x7ff8123456789abcL,0xfff8abcdef123456L,0x7ff0000000000001L};
        for(long bits:doubles){double value=Double.longBitsToDouble(bits);long actual=Double.doubleToRawLongBits(value);if(actual!=bits)throw new AssertionError("double raw"+Long.toHexString(bits));++checks;if(Double.isNaN(value)&&Double.doubleToLongBits(value)!=0x7ff8000000000000L)throw new AssertionError("double canonical");++checks;}
        ByteBuffer buffer=ByteBuffer.allocateDirect(128);
        for(ByteOrder order:new ByteOrder[]{ByteOrder.BIG_ENDIAN,ByteOrder.LITTLE_ENDIAN}) {
            buffer.order(order);
            for(int i=0;i<floats.length;++i){int position=1+i*4;buffer.putFloat(position,Float.intBitsToFloat(floats[i]));if(buffer.getInt(position)!=floats[i])throw new AssertionError("unaligned float buffer");++checks;}
            for(int i=0;i<doubles.length;++i){int position=1+i*8;buffer.putDouble(position,Double.longBitsToDouble(doubles[i]));if(buffer.getLong(position)!=doubles[i])throw new AssertionError("unaligned double buffer");++checks;}
        }
        int count=8192;long before=System.nanoTime();long sum=0;
        for(int i=0;i<count;++i){int bits=i*0x9e3779b9;sum+=Float.floatToRawIntBits(Float.intBitsToFloat(bits));}
        long rawNs=System.nanoTime()-before;before=System.nanoTime();
        for(int i=0;i<count;++i){int position=(i&15)*4;buffer.putFloat(position,(float)i);sum+=buffer.getInt(position);}
        long bufferNs=System.nanoTime()-before;sink=sum;
        if(rawNs<=0||bufferNs<=0||sum!=9516446150656L)throw new AssertionError("benchmark integrity");
        lastRaw=rawNs;lastBuffer=bufferNs;lastSum=sum;lastCount=checks;
        System.out.println("REAL_MINECRAFT_BIT_BENCH {\"checks\":"+checks+",\"iterations\":"+count+",\"rawBitRoundtripNs\":"+rawNs+",\"directBufferPutFloatNs\":"+bufferNs+",\"checksum\":"+sum+"}");
        return checks;
    }
    public static void main(String[] args){System.out.println("FLOAT_BITS_CHECKS "+run());}
}
