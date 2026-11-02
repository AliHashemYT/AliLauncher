package org.ps4java.legacy;
import java.util.concurrent.atomic.AtomicLongArray;
import java.lang.management.*;
/** Bounded aggregate wall timings; nested categories overlap, no per-chunk disk writes. */
public final class LegacyServerWork{
 private LegacyServerWork(){}
 private static final AtomicLongArray count=new AtomicLongArray(8),ns=new AtomicLongArray(8),max=new AtomicLongArray(8);
 private static final String[] names={"worldTick","terrain","decorate","lightColumn","loadChunk","saveChunk","scheduledTickSaveQuery","densityNoise"};
 public static long begin(){return System.nanoTime();}
 public static void end(int stage,long begin){long elapsed=System.nanoTime()-begin;count.incrementAndGet(stage);ns.addAndGet(stage,elapsed);long old;do{old=max.get(stage);if(elapsed<=old)return;}while(!max.compareAndSet(stage,old,elapsed));}
 public static String metrics(){StringBuilder s=new StringBuilder(" LEGACY_SERVER_WORK");for(int i=0;i<names.length;i++)s.append(' ').append(names[i]).append("Count=").append(count.get(i)).append(" sumUs=").append(ns.get(i)/1000).append(" maxUs=").append(max.get(i)/1000);try{CompilationMXBean c=ManagementFactory.getCompilationMXBean();s.append(" compiler=").append(c==null?"unavailable":c.getName().replace(' ','_')).append(" compilationMs=").append(c!=null&&c.isCompilationTimeMonitoringSupported()?c.getTotalCompilationTime():-1);}catch(UnsupportedOperationException ignored){}return s.toString();}
}
