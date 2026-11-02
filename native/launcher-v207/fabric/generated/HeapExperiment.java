package org.ps4java.launch;
/** Only the explicit2GiB experiment: a bounded live set exceeding the former heap, before any save is opened. */
public final class HeapExperiment {
 private static volatile long checksum;
 private static long allocate(int mib){
  final int block=16*1024*1024;byte[][] held=new byte[mib/16][];long sum=0;
  int completed=0;
  try{for(int i=0;i<held.length;i++){byte[] a=new byte[block];held[i]=a;for(int p=0;p<a.length;p+=4096)a[p]=(byte)(i+1);a[a.length-1]=(byte)~i;completed++;}}
  catch(OutOfMemoryError failure){held=null;System.gc();System.out.println("HEAP_EXPERIMENT {\"stage\":\"allocation_failed\",\"successfullyHeldBytes\":"+((long)completed*block)+",\"error\":\"OutOfMemoryError\"}");throw failure;}
  for(int i=0;i<held.length;i++){byte[] a=held[i];for(int p=0;p<a.length;p+=4096){if(a[p]!=(byte)(i+1))throw new AssertionError("Heap page sentinel changed");sum+=a[p];}if(a[a.length-1]!=(byte)~i)throw new AssertionError("Heap tail sentinel changed");}
  checksum=sum;return Runtime.getRuntime().totalMemory();
 }
 public static void run(){
  int mib=Integer.getInteger("ps4java.heap.probeMiB",0);if(mib==0)return;if(mib!=1664)throw new IllegalArgumentException("Unapproved heap experiment size");
  Runtime r=Runtime.getRuntime();long start=System.nanoTime();
  System.out.println("HEAP_EXPERIMENT {\"stage\":\"begin\",\"liveArrayTargetMiB\":"+mib+",\"runtimeMaxBytes\":"+r.maxMemory()+",\"committedBytes\":"+r.totalMemory()+",\"scope\":\"before_Minecraft_world_files_are_opened\"}");
  if(r.maxMemory()<1728L*1024*1024)throw new IllegalStateException("Requested2GiB experiment did not receive sufficient actual JVM capacity");
  long committed=allocate(mib);long allocEnd=System.nanoTime();System.gc();
  System.out.println("HEAP_EXPERIMENT {\"stage\":\"passed\",\"liveArrayBytesVerified\":"+((long)mib*1024*1024)+",\"committedAtHighWaterBytes\":"+committed+",\"allocationAndVerificationMs\":"+((allocEnd-start)/1000000)+",\"recoveryGcMs\":"+((System.nanoTime()-allocEnd)/1000000)+",\"usedAfterRecoveryBytes\":"+(r.totalMemory()-r.freeMemory())+",\"runtimeMaxBytes\":"+r.maxMemory()+",\"checksum\":"+checksum+",\"doesNotCertifyGameplayOrGpuHeadroom\":true}");
 }
 public static void main(String[] args){run();}
}
