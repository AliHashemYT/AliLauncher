// AliLauncher — created and maintained by AliHashemYT.
// Correctness first: actual Java work, compiled-code evidence lives in VM logs.
import java.lang.management.*;
import java.util.*;
public final class C2Benchmark252 {
    static volatile long sink;
    static long kernel(int rounds){long x=0x123456789abcdefL;for(int n=0;n<rounds;n++){x^=x<<13;x^=x>>>7;x^=x<<17;}return x;}
    static int exception(int n){try{return 100/n;}catch(ArithmeticException expected){return 73;}}
    static long longDivide(long a,long b){try{return a/b;}catch(ArithmeticException expected){return 79;}}
    static int remainder(int a,int b){try{return a%b;}catch(ArithmeticException expected){return 83;}}
    static final class Node{final long value;final Node next;Node(long v,Node n){value=v;next=n;}}
    static long objects(int n){Node p=null;for(int k=0;k<n;k++)p=new Node(k,p);long sum=0;for(;p!=null;p=p.next)sum+=p.value;return sum;}
    static long arrays(int n){int[]a=new int[n];for(int k=0;k<n;k++)a[k]=k^0x55;long sum=0;for(int k:a)sum+=k;return sum;}
    public static void run()throws Exception{
        long start=System.nanoTime();System.out.println("C2_252_BEGIN vm="+System.getProperty("java.vm.name")+" processors="+Runtime.getRuntime().availableProcessors()+" maxHeap="+Runtime.getRuntime().maxMemory());
        List<GarbageCollectorMXBean> collectors=ManagementFactory.getGarbageCollectorMXBeans();boolean parallel=false;
        for(var gc:collectors){System.out.println("C2_252_GC name="+gc.getName());if(gc.getName().contains("PS"))parallel=true;}
        if(!parallel)throw new AssertionError("Requested Parallel GC not active");
        if(exception(0)!=73||longDivide(100,0)!=79||remainder(100,0)!=83)throw new AssertionError("Interpreter implicit exception recovery");
        System.out.println("C2_252_INTERPRETER_EXCEPTION_PASS");
        long expected=kernel(10000);for(int n=0;n<3000;n++){if(kernel(10000)!=expected||exception(4)!=25||longDivide(100,4)!=25||remainder(100,4)!=0)throw new AssertionError("Compiled arithmetic mismatch");}
        for(int n=0;n<3000;n++){if(exception(0)!=73||longDivide(100,0)!=79||remainder(100,0)!=83||longDivide(Long.MIN_VALUE,-1)!=Long.MIN_VALUE||remainder(Integer.MIN_VALUE,-1)!=0)throw new AssertionError("Compiled implicit exception/overflow recovery");}
        System.out.println("C2_252_WARM_EXCEPTION_PASS");
        for(int n=0;n<300;n++){if(objects(10000)!=49995000L)throw new AssertionError("Object/GC mismatch");if(arrays(4096)!=8386560L)throw new AssertionError("Array mismatch");}
        System.out.println("C2_252_OBJECT_ARRAY_PASS");
        long before=System.nanoTime();for(int n=0;n<100;n++)sink^=kernel(100000);long arithmetic=System.nanoTime()-before;
        Thread[] workers=new Thread[4];long[]results=new long[4];
        for(int n=0;n<workers.length;n++){final int index=n;workers[n]=new Thread(()->{long s=0;for(int k=0;k<100;k++)s+=objects(5000);results[index]=s;},"ali-c2-worker-"+n);workers[n].start();}
        for(Thread t:workers)t.join();for(long v:results)if(v!=1249750000L)throw new AssertionError("Parallel worker/GC mismatch");
        System.gc();
        for(var gc:collectors)System.out.println("C2_252_GC_RESULT name="+gc.getName()+" count="+gc.getCollectionCount()+" millis="+gc.getCollectionTime());
        System.out.println("C2_252_JAVA_PASS arithmeticNs="+arithmetic+" elapsedNs="+(System.nanoTime()-start)+" usedHeap="+(Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory()));
    }
    public static void main(String[]args)throws Exception{run();}
}
