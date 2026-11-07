// AliLauncher — created and maintained by AliHashemYT.
// Correctness first: actual Java work, compiled-code evidence lives in VM logs.
import java.lang.management.*;
import java.util.*;
public final class C2Benchmark251 {
    static volatile long sink;
    static long kernel(int rounds){long x=0x123456789abcdefL;for(int n=0;n<rounds;n++){x^=x<<13;x^=x>>>7;x^=x<<17;}return x;}
    static int exception(int n){try{return 100/n;}catch(ArithmeticException expected){return 73;}}
    static final class Node{final long value;final Node next;Node(long v,Node n){value=v;next=n;}}
    static long objects(int n){Node p=null;for(int k=0;k<n;k++)p=new Node(k,p);long sum=0;for(;p!=null;p=p.next)sum+=p.value;return sum;}
    static long arrays(int n){int[]a=new int[n];for(int k=0;k<n;k++)a[k]=k^0x55;long sum=0;for(int k:a)sum+=k;return sum;}
    public static void run()throws Exception{
        long start=System.nanoTime();System.out.println("C2_251_BEGIN vm="+System.getProperty("java.vm.name")+" processors="+Runtime.getRuntime().availableProcessors()+" maxHeap="+Runtime.getRuntime().maxMemory());
        List<GarbageCollectorMXBean> collectors=ManagementFactory.getGarbageCollectorMXBeans();boolean parallel=false;
        for(var gc:collectors){System.out.println("C2_251_GC name="+gc.getName());if(gc.getName().contains("PS"))parallel=true;}
        if(!parallel)throw new AssertionError("Requested Parallel GC not active");
        long expected=kernel(10000);for(int n=0;n<2000;n++){if(kernel(10000)!=expected||exception(0)!=73||exception(4)!=25)throw new AssertionError("Compiled arithmetic/exception mismatch");}
        for(int n=0;n<300;n++){if(objects(10000)!=49995000L)throw new AssertionError("Object/GC mismatch");if(arrays(4096)!=8386560L)throw new AssertionError("Array mismatch");}
        long before=System.nanoTime();for(int n=0;n<100;n++)sink^=kernel(100000);long arithmetic=System.nanoTime()-before;
        Thread[] workers=new Thread[4];long[]results=new long[4];
        for(int n=0;n<workers.length;n++){final int index=n;workers[n]=new Thread(()->{long s=0;for(int k=0;k<100;k++)s+=objects(5000);results[index]=s;},"ali-c2-worker-"+n);workers[n].start();}
        for(Thread t:workers)t.join();for(long v:results)if(v!=1249750000L)throw new AssertionError("Parallel worker/GC mismatch");
        System.gc();
        for(var gc:collectors)System.out.println("C2_251_GC_RESULT name="+gc.getName()+" count="+gc.getCollectionCount()+" millis="+gc.getCollectionTime());
        System.out.println("C2_251_JAVA_PASS arithmeticNs="+arithmetic+" elapsedNs="+(System.nanoTime()-start)+" usedHeap="+(Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory()));
    }
    public static void main(String[]args)throws Exception{run();}
}
