package org.ps4java.legacy;

import java.util.Arrays;
import java.util.concurrent.atomic.AtomicLongArray;

/** Fixed-size timing counters. No terrain/player contents and no per-frame disk writes. */
public final class LegacyTrace {
    private static final AtomicLongArray counts=new AtomicLongArray(4),nanos=new AtomicLongArray(4),max=new AtomicLongArray(4);
    private static final long[] frames=new long[1024];private static int next,size;
    private LegacyTrace(){}
    public static long begin(){return System.nanoTime();}
    public static void end(int metric,long begin){long n=System.nanoTime()-begin;counts.incrementAndGet(metric);nanos.addAndGet(metric,n);long old;do{old=max.get(metric);if(n<=old)break;}while(!max.compareAndSet(metric,old,n));}
    public static synchronized void frame(long begin){frames[next]=System.nanoTime()-begin;next=(next+1)%frames.length;size=Math.min(size+1,frames.length);}
    public static void screen(Object screen,long begin){System.out.println("LEGACY189_TRANSITION screen="+(screen==null?"game":screen.getClass().getName())+" elapsedUs="+((System.nanoTime()-begin)/1000));}
    public static void world(Object world,boolean end,long begin){System.out.println("LEGACY189_TRANSITION world="+(world!=null?"attach":"unload")+" event="+(end?"end":"begin")+" elapsedUs="+(end?(System.nanoTime()-begin)/1000:0));}
    public static String metrics(){StringBuilder b=new StringBuilder();String[] names={"meshBuild","listUpload","vboUpload","uploadEnqueue"};for(int i=0;i<4;i++)b.append(' ').append(names[i]).append("Count=").append(counts.get(i)).append(" sumUs=").append(nanos.get(i)/1000).append(" maxUs=").append(max.get(i)/1000);long[] values; synchronized(LegacyTrace.class){values=Arrays.copyOf(frames,size);size=next=0;}if(values.length>0){Arrays.sort(values);long total=0;for(long n:values)total+=n;b.append(" frameSamples=").append(values.length).append(" meanFrameUs=").append(total/values.length/1000).append(" p95FrameUs=").append(values[Math.min(values.length-1,(int)Math.ceil(values.length*.95)-1)]/1000).append(" worstFrameUs=").append(values[values.length-1]/1000);}return b.toString();}
}
