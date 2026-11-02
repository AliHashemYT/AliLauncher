package org.ps4java.launch;

import java.io.PrintStream;
import java.lang.management.ManagementFactory;
import java.lang.management.ThreadMXBean;
import java.lang.reflect.Method;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.atomic.AtomicLong;

/** Coarse, bounded loading counters. No terrain, futures, saves or worker policy is changed. */
public final class ChunkTimings {
    static final String[] LABELS={"world.open","world.create","spawn.prepare","structure.starts","structure.references","biomes.work","noise.work","surface.work","carvers.work","features.work","lighting.initialize","lighting.propagate","lighting.runTasks","chunk.serialize","chunk.deserialize","region.read","region.write","region.force","status.load","status.generate","mesh.task","mesh.rebuild","gpu.vertexUpload","block.clientBreak","block.serverBreak","block.clientUse","block.serverUse","mesh.context","server.worldTick","chunk.clientApply","mesh.update","mesh.waitOrUpload","chunk.serverRequest","mesh.dirty","mesh.activated","gpu.regionUpload"};
    private static final String[] STATUSES={"empty","structure_starts","structure_references","biomes","noise","surface","carvers","features","initialize_light","light","spawn","full","unknown"};
    private static final Row[] rows=new Row[LABELS.length+STATUSES.length*2];
    private static final AtomicLong overhead=new AtomicLong(),failures=new AtomicLong();
    private static final AtomicLong loadingCalls=new AtomicLong();
    private static final ThreadMXBean tm=ManagementFactory.getThreadMXBean();
    private static volatile boolean nativeClock,enabled,configured;
    private static volatile String phase="startup";
    private static long startNs;
    private static final int MAX_PENDING=8192;
    private static native long threadCpuNanos();
    private static final class Row {
        long entered,completed,failed,cpuNs,cpuSamples,syncNs,asyncNs,asyncCompleted,pending,peakPending,dropped,minStart=Long.MAX_VALUE,maxEnd,maxCallNs,renderCalls,renderCpuNs;
        final long[] histogram=new long[32];
        synchronized void begin(long now){entered++;minStart=Math.min(minStart,now);}
        synchronized void end(long wall,long cpu,boolean error,long now,boolean render){completed++;maxCallNs=Math.max(maxCallNs,wall);if(render){renderCalls++;if(cpu>=0)renderCpuNs+=cpu;}if(error)failed++;syncNs+=wall;if(cpu>=0){cpuNs+=cpu;cpuSamples++;}maxEnd=Math.max(maxEnd,now);int bucket=0;long us=wall/1000;while(us>1&&bucket<31){us>>=1;bucket++;}histogram[bucket]++;}
        synchronized boolean pending(){if(pending>=MAX_PENDING){dropped++;return false;}pending++;peakPending=Math.max(peakPending,pending);return true;}
        synchronized void future(long ns,boolean error,long now){pending--;asyncNs+=ns;asyncCompleted++;if(error)failed++;maxEnd=Math.max(maxEnd,now);}
    }
    static {for(int i=0;i<rows.length;i++)rows[i]=new Row();}
    static final class Span {final Row row;final long begin,cpu;final int id;final Object trace;final boolean render;Span(Row r,int id,long now,long cpu,Object trace){row=r;this.id=id;begin=now;this.cpu=cpu;this.trace=trace;render=Thread.currentThread().getName().equals("Render thread");}}
    public static void configure(boolean nativeEvents){configure(nativeEvents,System.nanoTime());}
    public static void configure(boolean nativeEvents,long originNs){startNs=originNs;nativeClock=nativeEvents;configured=true;enabled=Boolean.getBoolean("ps4java.chunk.profile");if(enabled)StreamTrace.configure(originNs);}
    private static long cpu(){
        try {if(nativeClock)return threadCpuNanos();if(tm.isCurrentThreadCpuTimeSupported()&&tm.isThreadCpuTimeEnabled())return tm.getCurrentThreadCpuTime();}
        catch(Throwable unavailable){failures.incrementAndGet();nativeClock=false;}
        return -1;
    }
    public static void phase(String value,long now){phase=value;StreamTrace.phase(value);dump(System.out,now);/* Starts/ends are also hooked, so observer polling cannot miss opening work. */}
    private static int status(Object value){
        try {String s=String.valueOf(value);int colon=s.indexOf(':');if(colon>=0)s=s.substring(colon+1);for(int i=0;i<STATUSES.length-1;i++)if(STATUSES[i].equals(s))return i;}
        catch(Throwable unavailable){failures.incrementAndGet();}return STATUSES.length-1;
    }
    private static volatile Class<?> chunkType;
    private static volatile Method chunkStatus;
    private static int chunkStatus(Object chunk){
        try {if(chunk==null)return -1;Class<?> type=chunkType;if(type==null){type=Class.forName(FabricNames.className("ddx"),false,chunk.getClass().getClassLoader());chunkStatus=FabricNames.getMethod(type,"j");chunkType=type;}
            return type.isInstance(chunk)?status(chunkStatus.invoke(chunk)):-1;
        }catch(Throwable unavailable){failures.incrementAndGet();return -1;}
    }
    private static final AtomicLong diskFull=new AtomicLong(),diskPartial=new AtomicLong(),diskLitFull=new AtomicLong();
    private static volatile Method lightOn;
    /** Called only from coarse wrappers. Exceptions in observation never alter game results. */
    public static Object enter(int id,Object receiver,Object detail){
        if(!configured||!enabled||id<0||id>=LABELS.length)return null;
        if(id==22&&!StreamTrace.actionWindow())return null; // Generic HUD upload is not a chunk upload.
        long overheadStart=System.nanoTime();
        try {
            // Instrument the load path, not normal gameplay or saving after entry.
            if(id!=0&&id!=1&&id!=2&&loadingCalls.get()==0&&!phase.equals("world-loading")&&!phase.equals("world"))return null;
            if(id==0||id==1||id==2)loadingCalls.incrementAndGet();
            int row=id;
            if(id==18||id==19)row=LABELS.length+(id-18)*STATUSES.length+status(receiver);
            long now=System.nanoTime(),c=cpu();Row r=rows[row];r.begin(now);return new Span(r,id,now,c,StreamTrace.begin(id,receiver,detail,now));
        }catch(Throwable unavailable){failures.incrementAndGet();return null;}
        finally {overhead.addAndGet(System.nanoTime()-overheadStart);}
    }
    public static void exit(Object token,Object result,Throwable error){
        if(!(token instanceof Span))return;
        long overheadStart=System.nanoTime();
        try {
            Span span=(Span)token;long now=System.nanoTime(),c=cpu();long delta=span.cpu>=0&&c>=span.cpu?c-span.cpu:-1;
            span.row.end(Math.max(0,now-span.begin),delta,error!=null,now,span.render);StreamTrace.end(span.trace,result,error,now);
            if(span.id==0||span.id==1||span.id==2)loadingCalls.decrementAndGet();
            if(span.id==14&&error==null){int s=chunkStatus(result);if(s==STATUSES.length-2){diskFull.incrementAndGet();try{Method m=lightOn;if(m==null)lightOn=m=FabricNames.getMethod(chunkType,"v");if(Boolean.TRUE.equals(m.invoke(result)))diskLitFull.incrementAndGet();}catch(Throwable ignored){failures.incrementAndGet();}}else if(s>=0)diskPartial.incrementAndGet();}
            if(error==null&&result instanceof CompletableFuture<?>){
                if(span.row.pending())((CompletableFuture<?>)result).whenComplete((value,failure)->{long end=System.nanoTime();span.row.future(Math.max(0,end-span.begin),failure!=null,end);StreamTrace.future(span.trace,failure,end);});
            }
        }catch(Throwable unavailable){failures.incrementAndGet();}
        finally {overhead.addAndGet(System.nanoTime()-overheadStart);}
    }
    private static long percentile(Row r,double fraction){long target=(long)Math.ceil(r.completed*fraction),sum=0;for(int i=0;i<r.histogram.length;i++){sum+=r.histogram[i];if(sum>=target)return 1L<<(i+1);}return -1;}
    public static void dump(PrintStream out,long now){
        if(!enabled)return;
        if(FabricNames.enabled())out.println("FABRIC_NAME_CACHE "+FabricNames.cacheSnapshot());
        out.println("CHUNK_PROFILE_META {\"elapsedMs\":"+((now-startNs)/1000000L)+",\"phase\":\""+phase+"\",\"clock\":\""+(nativeClock?"guarded_getrusage_RUSAGE_THREAD":"ThreadMXBean_or_unavailable")+"\",\"observerErrors\":"+failures.get()+",\"hookOverheadNs\":"+overhead.get()+",\"diskFullDeserializations\":"+diskFull.get()+",\"diskFullLitDeserializations\":"+diskLitFull.get()+",\"diskPartialDeserializations\":"+diskPartial.get()+",\"countsAreMethodCallsNotUniqueChunks\":true,\"inclusiveCountersOverlap\":true,\"asyncLatencyIsNotCpuOrWaitTime\":true}");
        out.println("GPU_STORAGE "+GpuStorage.snapshot());
        StreamTrace.dump(out,now);
        for(int i=0;i<rows.length;i++){
            Row r=rows[i];synchronized(r){if(r.entered==0)continue;String label=i<LABELS.length?LABELS[i]:(i<LABELS.length+STATUSES.length?"status.load.":"status.generate.")+STATUSES[(i-LABELS.length)%STATUSES.length];
                long active=r.entered-r.completed,span=r.maxEnd>=r.minStart?r.maxEnd-r.minStart:0;
                out.println("CHUNK_PROFILE {\"elapsedMs\":"+((now-startNs)/1000000L)+",\"stage\":\""+label+"\",\"entered\":"+r.entered+",\"completed\":"+r.completed+",\"failed\":"+r.failed+",\"active\":"+active+",\"syncElapsedNs\":"+r.syncNs+",\"threadCpuNs\":"+(r.cpuSamples==0?-1:r.cpuNs)+",\"cpuSamples\":"+r.cpuSamples+",\"renderCalls\":"+r.renderCalls+",\"renderThreadCpuNs\":"+r.renderCpuNs+",\"maxCallNs\":"+r.maxCallNs+",\"p50UpperUs\":"+percentile(r,.5)+",\"p95UpperUs\":"+percentile(r,.95)+",\"p99UpperUs\":"+percentile(r,.99)+",\"futureLatencyNs\":"+r.asyncNs+",\"futureCompleted\":"+r.asyncCompleted+",\"pending\":"+r.pending+",\"peakPending\":"+r.peakPending+",\"droppedFutureObservations\":"+r.dropped+",\"observedSpanNs\":"+span+"}");
            }
        }
    }
}
