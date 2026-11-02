package org.ps4java.launch;
import java.util.*;
import java.util.concurrent.*;
/** Fixed-work concurrency experiment, NOT a Minecraft or JVM-core-count benchmark. */
public final class CpuScaling {
 private static volatile long sink;
 public static long compiledKernel(int seed){long x=seed;for(int i=0;i<262144;i++)x=Long.rotateLeft(x*6364136223846793005L+1442695040888963407L,17)^i;return x;}
 public static void run()throws Exception{
  int allowed=Integer.getInteger("ps4java.allowed.cores",1);if(allowed<3)return;
  for(int i=0;i<100;i++)sink=compiledKernel(i);
  long expected=0;for(int i=0;i<24;i++)expected+=compiledKernel(i);
  for(int workers=3;workers<=Math.min(allowed,6);workers++){
   ExecutorService pool=Executors.newFixedThreadPool(workers);long[] times=new long[3];long checksum=0;
   try{for(int round=0;round<3;round++){List<Callable<Long>> tasks=new ArrayList<>();for(int task=0;task<24;task++){final int seed=task;tasks.add(()->compiledKernel(seed));}
     long start=System.nanoTime();List<Future<Long>> futures=pool.invokeAll(tasks,3,TimeUnit.SECONDS);long result=0;
     for(Future<Long> future:futures){if(future.isCancelled())throw new TimeoutException("bounded CPU scaling round");result+=future.get();}
     times[round]=System.nanoTime()-start;if(result!=expected)throw new AssertionError("CPU worker checksum");checksum=result;}
   }finally{pool.shutdownNow();if(!pool.awaitTermination(5,TimeUnit.SECONDS))throw new IllegalStateException("CPU probe workers still running");}
   Arrays.sort(times);System.out.println("REAL_MINECRAFT_CPU_SCALING {\"workers\":"+workers+",\"allowedCores\":"+allowed+",\"jvmReportedProcessors\":"+Runtime.getRuntime().availableProcessors()+",\"tasks\":24,\"iterationsPerTask\":262144,\"medianNs\":"+times[1]+",\"minNs\":"+times[0]+",\"maxNs\":"+times[2]+",\"checksum\":"+checksum+",\"scope\":\"fixed_work_explicit_Java_threads_not_Minecraft_or_ActiveProcessorCount_comparison\"}");
  }
 }
 public static void main(String[] args)throws Exception{run();}
}
