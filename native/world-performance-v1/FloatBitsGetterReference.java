package org.ps4java.launch;
/** Host reference for the native adapter's exact getter names/signatures. */
public final class FloatBitsGetterReference {
    public static void main(String[] ignored) throws Exception {
        int checks=0;
        if(FloatBitsProbe.lastChecks()!=0)throw new AssertionError("initial count");++checks;
        for(int arm=0;arm<2;++arm) {
            if(FloatBitsProbe.run()!=96)throw new AssertionError("run count");++checks;
            if(FloatBitsProbe.lastChecks()!=96)throw new AssertionError("getter count");++checks;
            if(FloatBitsProbe.lastChecksum()!=9516446150656L)throw new AssertionError("checksum");++checks;
            if(FloatBitsProbe.lastRawBitRoundtripNs()<=0)throw new AssertionError("raw time");++checks;
            if(FloatBitsProbe.lastDirectBufferPutFloatNs()<=0)throw new AssertionError("buffer time");++checks;
        }
        System.out.println("FLOAT_BITS_GETTERS_REFERENCE {\"checks\":"+checks+",\"targetFastLeafExercised\":false}");
    }
}
