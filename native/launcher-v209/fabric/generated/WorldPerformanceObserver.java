package org.ps4java.launch;

import java.io.PrintStream;
import java.lang.management.*;
import java.lang.reflect.*;
import java.util.*;

/** Sparse read-only measurements of the original signed 1.20.1 client/server. */
public final class WorldPerformanceObserver {
    static volatile boolean nativeEvents;
    private static volatile Thread cachedRender;
    private final long startNs;
    private final PrintStream out;
    private final WorldDiagnosticPolicy policy;
    private final ThreadMXBean threads=ManagementFactory.getThreadMXBean();
    private long nextMetricNs, nextThreadsNs, lastObservationNs;
    private int samples;
    private String lastProgress="";
    private boolean stopScheduled, demoRequested;
    private String previousPhase="";
    public WorldPerformanceObserver(long startNs, String mode, int maximumSeconds, PrintStream out) {
        this.startNs=startNs;this.out=Objects.requireNonNull(out);
        policy=new WorldDiagnosticPolicy(mode,maximumSeconds,20,30);
    }
    /** Enumerating references avoids Thread.getAllStackTraces' all-thread stack collection. */
    static Thread[] enumerateThreads() {
        ThreadGroup group=Thread.currentThread().getThreadGroup();
        while(group.getParent()!=null)group=group.getParent();
        int size=Math.min(4096,Math.max(32,group.activeCount()+16));
        for(int attempt=0;attempt<8;++attempt) {
            Thread[] values=new Thread[size];int count=group.enumerate(values,true);
            if(count<size || size==4096)return Arrays.copyOf(values,Math.min(count,size));
            size=Math.min(4096,size*2);
        }
        return new Thread[0];
    }
    public static Thread renderThread() {
        Thread cached=cachedRender;
        if(cached!=null&&cached.isAlive()&&cached.getName().equals("Render thread"))return cached;
        for(Thread thread:enumerateThreads())if(thread!=null&&thread.getName().equals("Render thread"))return cachedRender=thread;
        return null;
    }
    public static boolean inActualRenderLoop() {
        Thread thread=renderThread();if(thread==null)return false;
        for(StackTraceElement frame:thread.getStackTrace())if(frame.getClassName().equals(FabricNames.className("enn"))&&frame.getMethodName().equals(FabricNames.methodName("enn","f","(Z)V")))return true;
        return false;
    }
    public static String renderStack() { return stack(renderThread(),8); }
    private static String stack(Thread thread,int limit) {
        if(thread==null)return "unavailable";
        StackTraceElement[] frames=thread.getStackTrace();StringBuilder value=new StringBuilder();
        for(int i=0;i<Math.min(limit,frames.length);++i){if(i>0)value.append(" | ");value.append(frames[i].getClassName()).append('.').append(frames[i].getMethodName());}
        return value.toString();
    }
    private static String json(String value) {
        StringBuilder result=new StringBuilder("\"");
        for(int i=0;i<Math.min(value.length(),2048);++i){char c=value.charAt(i);if(c=='"'||c=='\\')result.append('\\').append(c);else if(c>=32&&c<127)result.append(c);else result.append('_');}
        return result.append('"').toString();
    }
    /** Sparse snapshot of the actual game's offscreen target, independent of HDMI/GLFW. */
    static String renderTarget(Object client) {
        try {
            Object target=FabricNames.getMethod(client.getClass(),"f").invoke(client);
            Class<?> type=Class.forName(FabricNames.className("egv"),false,client.getClass().getClassLoader());
            return "{\"available\":true,\"textureWidth\":"+FabricNames.getField(type,"c").getInt(target)
                +",\"textureHeight\":"+FabricNames.getField(type,"d").getInt(target)
                +",\"viewportWidth\":"+FabricNames.getField(type,"e").getInt(target)
                +",\"viewportHeight\":"+FabricNames.getField(type,"f").getInt(target)+"}";
        } catch(ReflectiveOperationException unavailable) { return "{\"available\":false}"; }
    }
    private long threadCpu(Thread thread) {
        try { return thread!=null&&threads.isThreadCpuTimeSupported()&&threads.isThreadCpuTimeEnabled()?threads.getThreadCpuTime(thread.getId()):-1; }
        catch(Throwable unavailable){return -1;}
    }
    private static long processCpu() {
        try {
            Object os=ManagementFactory.getOperatingSystemMXBean();
            Class<?> extension=Class.forName("com.sun.management.OperatingSystemMXBean");
            return ((Long)FabricNames.getMethod(extension,"getProcessCpuTime").invoke(os)).longValue();
        }catch(Throwable unavailable){return -1;}
    }
    private static Object field(Object value,String name) throws ReflectiveOperationException {
        Field f=FabricNames.getDeclaredField(value.getClass(),name);f.setAccessible(true);return f.get(value);
    }
    /** Known public percentage and private counters are observation only, never synthesized. */
    static String progress(Object screen) {
        if(screen==null||!FabricNames.name(screen).equals("eub"))return "null";
        try {
            Object listener=field(screen,"b");if(!FabricNames.name(listener).equals("ais"))return "null";
            int percent=((Integer)FabricNames.getMethod(listener.getClass(),"e").invoke(listener)).intValue();
            Object logger=field(listener,"a");int full=((Integer)field(logger,"c")).intValue(),target=((Integer)field(logger,"b")).intValue();
            Object statuses=field(listener,"b");int observed=statuses instanceof Map<?,?>?((Map<?,?>)statuses).size():-1;
            return "{\"source\":\"original_ais_aiq_read_only_best_effort\",\"percent\":"+percent+",\"fullChunks\":"+full+",\"targetChunks\":"+target+",\"statusEntries\":"+observed+",\"active\":"+field(listener,"g")+"}";
        }catch(Throwable unavailable){return "{\"source\":\"unavailable\",\"errorType\":"+json(FabricNames.name(unavailable))+"}";}
    }
    private void threadSamples(long now) {
        if(now<nextThreadsNs)return;nextThreadsNs=now+30_000_000_000L;
        int emitted=0;Thread[] candidates=enumerateThreads();
        Arrays.sort(candidates,Comparator.comparingInt(t->t==null?9:t.getName().equals("Render thread")?0:t.getName().equals("Server thread")?1:2));
        for(Thread thread:candidates) {
            if(thread==null||!thread.isAlive())continue;String name=thread.getName();
            if(!(name.equals("Render thread")||name.equals("Server thread")||name.startsWith("Worker-Main-")||name.startsWith("IO-Worker-")||name.startsWith("ForkJoinPool.commonPool-worker-")))continue;
            out.println("REAL_MINECRAFT_THREAD {\"elapsedMs\":"+((now-startNs)/1_000_000L)+",\"name\":"+json(name)+",\"state\":"+json(thread.getState().name())+",\"cpuTimeNs\":"+threadCpu(thread)+",\"stack\":"+json(stack(thread,12))+"}");
            if(++emitted==8)break;
        }
    }
    /** Uses the ORIGINAL demo button only in the isolated diagnostic mode. */
    public boolean openDemoWorld(Object client,Object observedScreen) {
        if(!policy.diagnostic()||demoRequested||observedScreen==null||!FabricNames.name(observedScreen).equals("euw"))return false;
        demoRequested=true;
        out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC original_demo_button_request_queued");out.flush();
        try {
            Method execute=FabricNames.getMethod(client.getClass(),"execute",Runnable.class);
            execute.invoke(client,(Runnable)()->{try {
                Object actual=FabricNames.getField(client.getClass(),"z").get(client);
                if(actual==null||!FabricNames.name(actual).equals("euw")){out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC screen_changed_before_request");return;}
                Class<?> base=actual.getClass();while(base!=null&&!base.getName().equals("euq"))base=base.getSuperclass();
                if(base==null)throw new ReflectiveOperationException("Original Screen base missing");
                Field width=FabricNames.getDeclaredField(base,"g"),height=FabricNames.getDeclaredField(base,"h");width.setAccessible(true);height.setAccessible(true);
                double x=width.getInt(actual)/2.0,y=height.getInt(actual)/4+58;
                Object accepted=FabricNames.getMethod(actual.getClass(),"a",double.class,double.class,int.class).invoke(actual,x,y,0);
                out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC original_demo_button_returned_"+String.valueOf(accepted));out.flush();
            }catch(Throwable failure){out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC demo_button_failed_"+FabricNames.name(failure));out.flush();}});
            return true;
        }catch(Throwable failure){out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC demo_request_schedule_failed_"+FabricNames.name(failure));out.flush();return false;}
    }
    /** Called from the existing observer, not from rendering or chunk-generation loops. */
    public void observe(Object client,Object screen,boolean world,long now) {
        String screenName=screen==null?"none":FabricNames.name(screen);
        boolean loading=screenName.equals("eub");String phase=world?"world":loading?"world-loading":screenName.equals("euw")?"title":"screen:"+screenName;
        if(!phase.equals(previousPhase)){out.println("REAL_MINECRAFT_PHASE {\"elapsedMs\":"+((now-startNs)/1_000_000L)+",\"phase\":"+json(phase)+"}");previousPhase=phase;ChunkTimings.phase(phase,now);if(nativeEvents)C1GameTelemetry.phase(world?3:loading?2:phase.equals("title")?1:0);}
        String currentProgress=loading?progress(screen):"null";
        if(loading&&!currentProgress.equals(lastProgress)){out.println("REAL_MINECRAFT_LOADING_PROGRESS {\"elapsedMs\":"+((now-startNs)/1_000_000L)+",\"listener\":"+currentProgress+"}");lastProgress=currentProgress;}
        if(now>=nextMetricNs) {
            nextMetricNs=now+10_000_000_000L;++samples;ChunkTimings.dump(out,now);Runtime memory=Runtime.getRuntime();
            long count=0,time=0;boolean gcAvailable=true;
            try {for(GarbageCollectorMXBean bean:ManagementFactory.getGarbageCollectorMXBeans()){long c=bean.getCollectionCount(),t=bean.getCollectionTime();if(c<0||t<0)gcAvailable=false;else{count+=c;time+=t;}}}catch(Throwable unavailable){gcAvailable=false;}
            out.println("REAL_MINECRAFT_WORLD_METRIC {\"elapsedMs\":"+((now-startNs)/1_000_000L)+",\"phase\":"+json(phase)+",\"progress\":"+progress(screen)+",\"processCpuTimeNs\":"+processCpu()+",\"threadCpuSupported\":"+threads.isThreadCpuTimeSupported()+",\"reportedProcessors\":"+memory.availableProcessors()+",\"liveThreads\":"+threads.getThreadCount()+",\"heapUsedBytes\":"+(memory.totalMemory()-memory.freeMemory())+",\"heapCommittedBytes\":"+memory.totalMemory()+",\"heapMaxBytes\":"+memory.maxMemory()+",\"gcCount\":"+(gcAvailable?count:-1)+",\"gcTimeMs\":"+(gcAvailable?time:-1)+",\"minecraftRenderTarget\":"+renderTarget(client)+",\"observerPreviousCallNs\":"+lastObservationNs+"}");
            try { ClassLoadingMXBean classes=ManagementFactory.getClassLoadingMXBean();out.println("REAL_MINECRAFT_CLASSES {\"elapsedMs\":"+((now-startNs)/1_000_000L)+",\"loaded\":"+classes.getLoadedClassCount()+",\"totalLoaded\":"+classes.getTotalLoadedClassCount()+",\"unloaded\":"+classes.getUnloadedClassCount()+"}");out.println("REAL_MINECRAFT_C1 "+C1GameTelemetry.sample(client.getClass())); }
            catch(Throwable failure){out.println("REAL_MINECRAFT_C1_ERROR "+FabricNames.name(failure));}
            threadSamples(now);out.flush();
        }
        WorldDiagnosticPolicy.Action action=policy.observe(now,loading,world);
        if(action==WorldDiagnosticPolicy.Action.REQUEST_NORMAL_STOP) {
            out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC normal_stop_requested");out.flush();
            try {Method execute=FabricNames.getMethod(client.getClass(),"execute",Runnable.class),stop=FabricNames.getMethod(client.getClass(),"p");execute.invoke(client,(Runnable)()->{try{stop.invoke(client);}catch(Throwable failure){out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC stop_failed_"+FabricNames.name(failure));}});stopScheduled=true;}
            catch(Throwable failure){out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC stop_schedule_failed_"+FabricNames.name(failure));}
        } else if(action==WorldDiagnosticPolicy.Action.REPORT_STOP_NOT_COMPLETED) {
            out.println("REAL_MINECRAFT_WORLD_DIAGNOSTIC stop_grace_expired_native_diagnostic_recovery_required");out.flush();
        }
    }
    public void observationCost(long nanos) {lastObservationNs=Math.max(0,nanos);}
    public boolean stopScheduled() {return stopScheduled;}
}
