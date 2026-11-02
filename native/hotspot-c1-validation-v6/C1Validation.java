package org.ps4java.perf;

/** The target requires actual HotSpot method-code inspection, not a flag. */
public final class C1Validation {
    private static volatile int sink;
    public static long lastElapsedNs,lastChecksum;
    public static int lastChecks,lastNativeStatus;
    private static native int compiledStatus();
    public static int kernel(int a,int b) {
        return (a*1664525+b)^((a>>>7)|(b<<11));
    }
    private static int reference(int a,int b) {
        long ua=((long)a)&0xffffffffL,ub=((long)b)&0xffffffffL;
        long product=(ua*1664525L+ub)&0xffffffffL;
        return (int)(product^((ua/128L)|((ub*2048L)&0xffffffffL)));
    }
    public static int run() {
        boolean host=Boolean.getBoolean("ps4java.c1.hostReference");
        int[] edges={0,1,-1,Integer.MIN_VALUE,Integer.MAX_VALUE,127,128,-128,65535,-65536,0x55555555,0xaaaaaaaa};
        int checks=0;
        for(int a:edges)for(int b:edges){if(kernel(a,b)!=reference(a,b))throw new AssertionError("Java int/shift semantics");++checks;}
        for(int i=0;i<8192;++i)sink=kernel(i,i*31);
        int status=host?-1:compiledStatus();
        int iterations=131072,repetitions=2;long checksum=0,expected=0;
        long start=System.nanoTime();
        for(int r=0;r<repetitions;++r)for(int i=0;i<iterations;++i)checksum+=kernel(i*17,r-i*31);
        long elapsed=System.nanoTime()-start;
        for(int r=0;r<repetitions;++r)for(int i=0;i<iterations;++i)expected+=reference(i*17,r-i*31);
        if(checksum!=expected)throw new AssertionError("Compiled result mismatch");
        // bit1 correctness, bit2 benchmark, bit4 actual installed/in-use C1 nmethod.
        lastElapsedNs=elapsed;lastChecksum=checksum;lastChecks=checks;lastNativeStatus=status;
        int result=3+(status==31?4:0);
        System.out.println("C1_VALIDATION {\"checks\":"+checks+",\"nativeMethodStatus\":"+status+",\"iterations\":"+iterations+",\"repetitions\":"+repetitions+",\"elapsedNs\":"+elapsed+",\"checksum\":"+checksum+",\"result\":"+result+",\"hostReference\":"+host+"}");
        if(!host&&status!=31)throw new AssertionError("No actual in-use C1 kernel");
        return result;
    }
    public static void main(String[] args){run();}
}
