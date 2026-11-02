package org.ps4java.legacy;

import java.lang.management.*;
import java.lang.reflect.*;
import java.util.*;

/** Sparse legacy-only observations; never requests exit or modifies world/server state. */
public final class LegacyDiagnostics {
    private static long nextStacks;
    private static final ThreadMXBean cpu=ManagementFactory.getThreadMXBean();
    private LegacyDiagnostics(){}
    private static Object field(Object o,String name)throws ReflectiveOperationException{Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(o);}
    public static String sample(LegacyLoader loader,Class<?> type,Object game,long elapsedMs) {
        String result=" "+loader.archiveMetrics()+LegacyTrace.metrics();
        try {
            if(game!=null) {
                Object world=type.getField("f").get(game),player=type.getField("h").get(game),screen=type.getField("m").get(game),settings=type.getField("t").get(game),render=type.getField("g").get(game);
                result+=" world="+(world!=null)+" player="+(player!=null)+" screen="+(screen==null?"game":screen.getClass().getName())+" distance="+field(settings,"c")+" requestedVbo="+field(settings,"u");
                if(render!=null){Object dispatcher=field(render,"N");result+=" meshPending="+((Collection<?>)field(dispatcher,"d")).size()+" uploadPendingApprox="+((Collection<?>)field(dispatcher,"h")).size()+" freeMeshBuilders="+((Collection<?>)field(dispatcher,"e")).size();}
            }
        }catch(ReflectiveOperationException unavailable){result+=" detailsUnavailable="+unavailable.getClass().getName();}
        long now=System.nanoTime();if(now>=nextStacks){nextStacks=now+30_000_000_000L;stacks(elapsedMs);}
        return result;
    }
    private static void stacks(long elapsedMs) {
        ThreadGroup group=Thread.currentThread().getThreadGroup();while(group.getParent()!=null)group=group.getParent();
        Thread[] threads=new Thread[Math.min(512,Math.max(64,group.activeCount()*2+16))];int n=group.enumerate(threads,true),emitted=0;
        for(int i=0;i<Math.min(n,threads.length);i++) {
            Thread t=threads[i];if(t==null||!t.isAlive())continue;String name=t.getName();
            if(!(name.equals("Client thread")||name.equals("Server thread")||name.equals("File IO Thread")||name.startsWith("Chunk Batcher ")))continue;
            StringBuilder stack=new StringBuilder();StackTraceElement[] trace=t.getStackTrace();for(int k=0;k<Math.min(14,trace.length);k++){if(k>0)stack.append('|');stack.append(trace[k].getClassName()).append('.').append(trace[k].getMethodName());}
            long time=-1;try{if(cpu.isThreadCpuTimeSupported()&&cpu.isThreadCpuTimeEnabled())time=cpu.getThreadCpuTime(t.getId());}catch(UnsupportedOperationException unavailable){}
            System.out.println("LEGACY189_THREAD elapsedMs="+elapsedMs+" name="+name+" state="+t.getState()+" cpuNs="+time+" stack="+stack);
            if(++emitted>=6)break;
        }
    }
}
