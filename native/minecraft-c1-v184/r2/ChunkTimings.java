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
    static final String[] LABELS={"world.open","world.create","spawn.prepare","structure.starts","structure.references","biomes.work","noise.work","surface.work","carvers.work","features.work","lighting.initialize","lighting.propagate","lighting.runTasks","chunk.serialize","chunk.deserialize","region.read","region.write","region.force","status.load","status.generate","mesh.task","mesh.rebuild","gpu.vertexUpload","server.request","server.send","client.decode","mesh.enqueue","mesh.uploadSchedule","mesh.bufferBind","unused29","unused30","client.unload"};
    private static final String[] STATUSES={"empty","structure_starts","structure_references","biomes","noise","surface","carvers","features","initialize_light","light","spawn","full","unknown"};
    private static final Row[] rows=new Row[LABELS.length+STATUSES.length*2];
    private static final AtomicLong overhead=new AtomicLong(),failures=new AtomicLong();
    private static final AtomicLong uploadSamples=new AtomicLong();
    private static final AtomicLong loadingCalls=new AtomicLong();
    private static final ThreadMXBean tm=ManagementFactory.getThreadMXBean();
    private static volatile boolean nativeClock,enabled,configured;
    private static volatile String phase="startup";
    private static long startNs;
    private static final int MAX_PENDING=8192;
    private static native long threadCpuNanos();
    private static final class Row {
        long entered,completed,failed,cpuNs,cpuSamples,syncNs,asyncNs,asyncCompleted,pending,peakPending,dropped,minStart=Long.MAX_VALUE,maxEnd;
        final long[] histogram=new long[16];
        synchronized void begin(long now){entered++;minStart=Math.min(minStart,now);}
        synchronized void end(long wall,long cpu,boolean error,long now){completed++;if(error)failed++;syncNs+=wall;if(cpu>=0){cpuNs+=cpu;cpuSamples++;}maxEnd=Math.max(maxEnd,now);int bucket=0;long us=wall/1000;while(us>1&&bucket<15){us>>=1;bucket++;}histogram[bucket]++;}
        synchronized boolean pending(){if(pending>=MAX_PENDING){dropped++;return false;}pending++;peakPending=Math.max(peakPending,pending);return true;}
        synchronized void future(long ns,boolean error,long now){pending--;asyncNs+=ns;asyncCompleted++;if(error)failed++;maxEnd=Math.max(maxEnd,now);}
    }
    static {for(int i=0;i<rows.length;i++)rows[i]=new Row();}
    static final class PipelineOnly {final Object token;PipelineOnly(Object token){this.token=token;}}
    static final class Span {Object pipeline;final Row row;final long begin,cpu;final int id;Span(Row r,int id,long now,long cpu){row=r;this.id=id;begin=now;this.cpu=cpu;}}
    public static void configure(boolean nativeEvents){configure(nativeEvents,System.nanoTime());}
    public static void configure(boolean nativeEvents,long originNs){startNs=originNs;nativeClock=nativeEvents;configured=true;enabled=Boolean.getBoolean("ps4java.chunk.profile");}
    private static long cpu(){
        try {if(nativeClock)return threadCpuNanos();if(tm.isCurrentThreadCpuTimeSupported()&&tm.isThreadCpuTimeEnabled())return tm.getCurrentThreadCpuTime();}
        catch(Throwable unavailable){failures.incrementAndGet();nativeClock=false;}
        return -1;
    }
    public static void phase(String value,long now){ChunkPipeline.phase(value);phase=value;dump(System.out,now);/* Starts/ends are also hooked, so observer polling cannot miss opening work. */}
    private static int status(Object value){
        try {String s=String.valueOf(value);int colon=s.indexOf(':');if(colon>=0)s=s.substring(colon+1);for(int i=0;i<STATUSES.length-1;i++)if(STATUSES[i].equals(s))return i;}
        catch(Throwable unavailable){failures.incrementAndGet();}return STATUSES.length-1;
    }
    private static volatile Class<?> chunkType;
    private static volatile Method chunkStatus;
    private static int chunkStatus(Object chunk){
        try {if(chunk==null)return -1;Class<?> type=chunkType;if(type==null){type=Class.forName("ddx",false,chunk.getClass().getClassLoader());chunkStatus=type.getMethod("j");chunkType=type;}
            return type.isInstance(chunk)?status(chunkStatus.invoke(chunk)):-1;
        }catch(Throwable unavailable){failures.incrementAndGet();return -1;}
    }
    private static final AtomicLong diskFull=new AtomicLong(),diskPartial=new AtomicLong(),diskLitFull=new AtomicLong();
    private static volatile Method lightOn;
    /** Called only from coarse wrappers. Exceptions in observation never alter game results. */
    public static Object enter(int id,Object receiver,Object detail){return enter(id,receiver,detail,null);}
    public static Object enter(int id,Object receiver,Object detail,Object world){
        if(!configured||!enabled||id<0||id>=LABELS.length)return null;
        Object pipeline=ChunkPipeline.enter(id,receiver,detail,world);
        if(id==28||(id==22&&(uploadSamples.incrementAndGet()&15)!=0))return pipeline;
        long overheadStart=System.nanoTime();
        try {
            // Instrument the load path, not normal gameplay or saving after entry.
            if(id!=0&&id!=1&&id!=2&&loadingCalls.get()==0&&!phase.equals("world-loading")&&!phase.equals("world"))return pipeline;
            if(id==0||id==1||id==2)loadingCalls.incrementAndGet();
            int row=id;
            if(id==18||id==19)row=LABELS.length+(id-18)*STATUSES.length+status(receiver);
            long now=System.nanoTime(),c=cpu();Row r=rows[row];r.begin(now);Span span=new Span(r,id,now,c);span.pipeline=pipeline;return span;
        }catch(Throwable unavailable){failures.incrementAndGet();return pipeline;}
        finally {overhead.addAndGet(System.nanoTime()-overheadStart);}
    }
    public static void exit(Object token,Object result,Throwable error){
        if(!(token instanceof Span)){ChunkPipeline.exit(token,result,error);return;}
        ChunkPipeline.exit(((Span)token).pipeline,result,error);
        long overheadStart=System.nanoTime();
        try {
            Span span=(Span)token;long now=System.nanoTime(),c=cpu();long delta=span.cpu>=0&&c>=span.cpu?c-span.cpu:-1;
            span.row.end(Math.max(0,now-span.begin),delta,error!=null,now);
            if(span.id==0||span.id==1||span.id==2)loadingCalls.decrementAndGet();
            if(span.id==14&&error==null){int s=chunkStatus(result);if(s==STATUSES.length-2){diskFull.incrementAndGet();try{Method m=lightOn;if(m==null)lightOn=m=chunkType.getMethod("v");if(Boolean.TRUE.equals(m.invoke(result)))diskLitFull.incrementAndGet();}catch(Throwable ignored){failures.incrementAndGet();}}else if(s>=0)diskPartial.incrementAndGet();}
            if(error==null&&result instanceof CompletableFuture<?>){
                if(span.row.pending())((CompletableFuture<?>)result).whenComplete((value,failure)->span.row.future(Math.max(0,System.nanoTime()-span.begin),failure!=null,System.nanoTime()));
            }
        }catch(Throwable unavailable){failures.incrementAndGet();}
        finally {overhead.addAndGet(System.nanoTime()-overheadStart);}
    }
    public static void dump(PrintStream out,long now){
        if(!enabled)return;
        out.println("CHUNK_PROFILE_META {\"elapsedMs\":"+((now-startNs)/1000000L)+",\"phase\":\""+phase+"\",\"clock\":\""+(nativeClock?"guarded_getrusage_RUSAGE_THREAD":"ThreadMXBean_or_unavailable")+"\",\"observerErrors\":"+failures.get()+",\"hookOverheadNs\":"+overhead.get()+",\"diskFullDeserializations\":"+diskFull.get()+",\"diskFullLitDeserializations\":"+diskLitFull.get()+",\"diskPartialDeserializations\":"+diskPartial.get()+",\"gpuUploadTimingSampleDivisor\":16,\"countsAreMethodCallsNotUniqueChunks\":true,\"inclusiveCountersOverlap\":true,\"asyncLatencyIsNotCpuOrWaitTime\":true}");
        for(int i=0;i<rows.length;i++){
            Row r=rows[i];synchronized(r){if(r.entered==0)continue;String label=i<LABELS.length?LABELS[i]:(i<LABELS.length+STATUSES.length?"status.load.":"status.generate.")+STATUSES[(i-LABELS.length)%STATUSES.length];
                long active=r.entered-r.completed,span=r.maxEnd>=r.minStart?r.maxEnd-r.minStart:0;
                out.println("CHUNK_PROFILE {\"elapsedMs\":"+((now-startNs)/1000000L)+",\"stage\":\""+label+"\",\"entered\":"+r.entered+",\"completed\":"+r.completed+",\"failed\":"+r.failed+",\"active\":"+active+",\"syncElapsedNs\":"+r.syncNs+",\"threadCpuNs\":"+(r.cpuSamples==0?-1:r.cpuNs)+",\"cpuSamples\":"+r.cpuSamples+",\"futureLatencyNs\":"+r.asyncNs+",\"futureCompleted\":"+r.asyncCompleted+",\"pending\":"+r.pending+",\"peakPending\":"+r.peakPending+",\"droppedFutureObservations\":"+r.dropped+",\"observedSpanNs\":"+span+"}");
            }
        }
    }
}
