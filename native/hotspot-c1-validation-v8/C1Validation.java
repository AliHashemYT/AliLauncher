package org.ps4java.perf;

import java.lang.ref.WeakReference;

/** Bounded x86/C1 semantic tests. Native inspection, not flags, proves C1. */
public final class C1Validation {
    static final boolean HOST = Boolean.getBoolean("ps4java.c1.hostReference");
    static volatile long sink;
    public static int lastChecks;
    public static long compiledNs, interpretedNs, compiledMinNs, interpretedMinNs,
        compiledMaxNs, interpretedMaxNs, benchmarkChecksum;
    public static long workerBefore0,workerBefore1,workerAfter0,workerAfter1;
    public static long concurrentGcBefore,concurrentGcAfter;
    public static long youngBefore,youngAfter,fullBefore,fullAfter,pressureBytes;
    public static int barrierOwnerOld,barrierValueYoung;
    private static volatile Object pressureSink;
    private static native int nativeTransform(int value);
    private static native int nativeStatus(int methodId);
    private static native long nativeCollections();
    private static native long nativeYoungCollections();
    private static native long nativeFullCollections();
    private static native boolean nativeIsOld(Object value);
    private static native boolean nativeIsYoung(Object value);
    private static volatile int fpSeed;
    static final class Node { final int value; Node next; Node(int v, Node n) { value=v; next=n; } }
    static final class Holder { Node current; }
    static final class ThreadState {
        volatile int ready; volatile boolean release; volatile Throwable failure;
        volatile int heartbeat0,heartbeat1;
        int count; long value0,value1;
    }
    private static void require(boolean value, String label) { if(!value) throw new AssertionError(label); }
    private static void ensureCompiled(int... ids) { if(!HOST)for(int id:ids)require(nativeStatus(id)==31,"actual installed C1 nmethod before cases"); }
    public static int compiledInt(int a,int b) { return (a*1664525+b)^((a>>>7)|(b<<11)); }
    private static int referenceInt(int a,int b) {
        long ua=((long)a)&0xffffffffL,ub=((long)b)&0xffffffffL;
        return (int)(((ua*1664525L+ub)&0xffffffffL)^((ua/128L)|((ub*2048L)&0xffffffffL)));
    }
    public static long compiledLong(long a,long b) { long x=a*6364136223846793005L+b; return ((x<<17)|(x>>>47))^(a>>>11); }
    private static long interpretedLong(long a,long b) { long x=a*6364136223846793005L+b; return ((x<<17)|(x>>>47))^(a>>>11); }
    public static float compiledFloat(float a,float b) { return a*b+a/(b+1.0f); }
    private static float interpretedFloat(float a,float b) { return a*b+a/(b+1.0f); }
    public static double compiledDouble(double a,double b) { return a*b+a/(b+1.0); }
    private static double interpretedDouble(double a,double b) { return a*b+a/(b+1.0); }
    public static long compiledConvert(double a) { return (long)a; }
    private static long interpretedConvert(double a) { return (long)a; }
    public static int compiledDiv(int a,int b) { return a/b; }
    public static long compiledLongDiv(long a,long b) { return a/b; }
    public static int compiledArray(int[] a,int index) { return a[index]; }
    public static int compiledField(Node n) { return n.value; }
    public static long compiledObjects(Holder h,int n) {
        for(int i=0;i<n;i++) h.current=new Node(i*31+7,h.current);
        long sum=0; for(Node p=h.current;p!=null;p=p.next) sum+=p.value;
        return sum;
    }
    private static int referenceNative(int value) { return (value*31)^0x2468ace0; }
    public static int compiledNative(int value) {
        return (HOST?referenceNative(value):nativeTransform(value))^0x13579bdf;
    }
    public static int compiledGcFrame(Object[] roots,boolean collect) {
        Node local=new Node(0x71ac35,null);
        roots[1]=local;
        int seed=fpSeed;
        double liveDouble=(seed+0.125)*1.25;
        float liveFloat=(seed+0.5f)*0.75f;
        int crossed=compiledNative(local.value);
        if(collect) System.gc();
        require(((Node)roots[1]).value==local.value,"compiled live oop after GC");
        require(Double.doubleToLongBits(liveDouble)==Double.doubleToLongBits((seed+0.125)*1.25),"double live across JNI/GC");
        require(Float.floatToIntBits(liveFloat)==Float.floatToIntBits((seed+0.5f)*0.75f),"float live across JNI/GC");
        return crossed;
    }
    public static int compiledSynchronized(ThreadState s) { synchronized(s) { return ++s.count; } }
    public static void compiledWorker(ThreadState s,int id,boolean wait) {
        if(wait) {
            // No global/static alias keeps these objects alive. Their only
            // strong roots across concurrent GC are this compiled frame.
            Node live=new Node(id+81,new Node(id+181,null));
            int spins=0;
            int ticks=0;
            double liveDouble=(id+1)*0.125;
            float liveFloat=(id+1)*0.5f;
            int nativeBefore=compiledNative(id);
            synchronized(s) { s.ready++; }
            while(!s.release) {
                if(spins<1000000){spins++;liveDouble+=0.25;liveFloat+=0.5f;}
                // Deliberately no JNI/native calls, allocations or yields in
                // this waiting loop. Concurrent GC must stop compiled Java.
                sink=((long)ticks*1664525L)^spins;
                if(id==0)s.heartbeat0=++ticks;else s.heartbeat1=++ticks;
            }
            require(compiledNative(id)==nativeBefore,"JNI transition after compiled polling loop");
            require(live.value==id+81&&live.next.value==id+181,"compiled local-only roots across safepoint");
            require(Double.doubleToLongBits(liveDouble)==Double.doubleToLongBits((id+1)*0.125+spins*0.25),"worker live double across safepoint/JNI");
            require(Float.floatToIntBits(liveFloat)==Float.floatToIntBits((id+1)*0.5f+spins*0.5f),"worker live float across safepoint/JNI");
        }
        long value=0;
        int count=wait?32768:16;
        for(int i=0;i<count;i++) {
            value+=compiledInt(i+id,i*17);
            compiledSynchronized(s);
            if((i&255)==0) require(compiledNative(i)==(referenceNative(i)^0x13579bdf),"worker JNI result");
        }
        if(id==0)s.value0=value;else s.value1=value;
    }
    // These two complete loop bodies intentionally have identical bytecode.
    // Only compiledWork is eligible for C1. The driver remains interpreted.
    public static long compiledWork(int n,int seed) {
        int state=seed; long sum=0;
        for(int i=0;i<n;i++) { state=(state*1664525+i)^((state>>>7)|(i<<11)); sum+=state; }
        return sum;
    }
    private static long interpretedWork(int n,int seed) {
        int state=seed; long sum=0;
        for(int i=0;i<n;i++) { state=(state*1664525+i)^((state>>>7)|(i<<11)); sum+=state; }
        return sum;
    }
    private static long referenceWork(int n,int seed) {
        long state=((long)seed)&0xffffffffL,sum=0;
        for(int i=0;i<n;i++) {
            long next=(((state*1664525L+i)&0xffffffffL)^((state/128L)|((((long)i)*2048L)&0xffffffffL)))&0xffffffffL;
            sum+=(int)next;state=next;
        }
        return sum;
    }
    public static int baseline() {
        int[] edges={0,1,-1,Integer.MIN_VALUE,Integer.MAX_VALUE,127,128,-128,65535,-65536,0x55555555,0xaaaaaaaa};
        int checks=0;
        for(int a:edges)for(int b:edges){require(compiledInt(a,b)==referenceInt(a,b),"int edge semantics");checks++;}
        for(int i=0;i<8192;i++)sink=compiledInt(i,i*31);
        ensureCompiled(0);
        for(int a:edges)for(int b:edges){require(compiledInt(a,b)==referenceInt(a,b),"compiled int edge semantics");checks++;}
        lastChecks=checks;return checks==288?1:0;
    }
    public static int numbers() {
        for(int i=0;i<8192;i++) {
            sink=compiledLong(i,i*37L);sink=(long)compiledFloat(i,3.0f);sink=(long)compiledDouble(i,3.0);sink=compiledConvert(i+0.25);
        }
        ensureCompiled(1,2,3,14);
        long[] longs={0,1,-1,Long.MIN_VALUE,Long.MAX_VALUE,127,128,-128,65535,-65536,0x5555555555555555L,0xaaaaaaaaaaaaaaaaL};
        int[] floats={0,0x80000000,1,0x80000001,0x00800000,0x80800000,0x3f800000,0xbf800000,0x7f7fffff,0xff7fffff,0x7f800000,0xff800000,0x7fc01234};
        long[] doubles={0,0x8000000000000000L,1,0x8000000000000001L,0x0010000000000000L,0x8010000000000000L,0x3ff0000000000000L,0xbff0000000000000L,0x7fefffffffffffffL,0xffefffffffffffffL,0x7ff0000000000000L,0xfff0000000000000L,0x7ff8123456789abcL};
        int checks=0;
        for(long a:longs)for(long b:longs){require(compiledLong(a,b)==interpretedLong(a,b),"long semantics");checks++;}
        for(int aa:floats)for(int bb:floats){float a=Float.intBitsToFloat(aa),b=Float.intBitsToFloat(bb);require(Float.floatToIntBits(compiledFloat(a,b))==Float.floatToIntBits(interpretedFloat(a,b)),"float/signed zero/NaN semantics");checks++;}
        for(long aa:doubles)for(long bb:doubles){double a=Double.longBitsToDouble(aa),b=Double.longBitsToDouble(bb);require(Double.doubleToLongBits(compiledDouble(a,b))==Double.doubleToLongBits(interpretedDouble(a,b)),"double/signed zero/NaN semantics");checks++;}
        for(long bits:doubles){double a=Double.longBitsToDouble(bits);require(compiledConvert(a)==interpretedConvert(a),"floating conversion");checks++;}
        require(compiledConvert(Double.NaN)==0 && compiledConvert(Double.POSITIVE_INFINITY)==Long.MAX_VALUE && compiledConvert(Double.NEGATIVE_INFINITY)==Long.MIN_VALUE,"conversion saturation");checks++;
        lastChecks=checks;return checks==496?1:0;
    }
    public static int exceptions() {
        int[] array={17,23};Node node=new Node(81,null);
        for(int i=0;i<8192;i++){sink=compiledDiv(i,7);sink=compiledLongDiv(i,7);sink=compiledArray(array,i&1);sink=compiledField(node);}
        ensureCompiled(4,5,6,7);
        int checks=0;
        try{compiledDiv(19,0);throw new AssertionError("int divide did not throw");}catch(ArithmeticException expected){checks++;}
        try{compiledLongDiv(19,0);throw new AssertionError("long divide did not throw");}catch(ArithmeticException expected){checks++;}
        require(compiledDiv(Integer.MIN_VALUE,-1)==Integer.MIN_VALUE,"int division overflow");checks++;
        require(compiledLongDiv(Long.MIN_VALUE,-1)==Long.MIN_VALUE,"long division overflow");checks++;
        try{compiledArray(array,-1);throw new AssertionError("negative index did not throw");}catch(ArrayIndexOutOfBoundsException expected){checks++;}
        try{compiledArray(array,2);throw new AssertionError("large index did not throw");}catch(ArrayIndexOutOfBoundsException expected){checks++;}
        try{compiledArray(null,0);throw new AssertionError("null array did not throw");}catch(NullPointerException expected){checks++;}
        try{compiledField(null);throw new AssertionError("null field did not throw");}catch(NullPointerException expected){checks++;}
        require(compiledArray(array,1)==23&&compiledField(node)==81,"compiled recovery after exceptions");checks++;
        lastChecks=checks;return checks==9?1:0;
    }
    public static int objects() {
        Holder holder=new Holder();
        for(int i=0;i<8192;i++){holder.current=null;sink=compiledObjects(holder,1);}
        ensureCompiled(8);
        holder.current=null;
        long sum=compiledObjects(holder,512),expected=31L*511L*512L/2+7L*512L;
        require(sum==expected,"compiled allocation/field sum");
        int count=0;for(Node n=holder.current;n!=null;n=n.next)count++;
        require(count==512,"compiled reference chain");
        for(int i=0;i<8192;i++)sink=compiledNative(i);
        ensureCompiled(10);
        for(int i=0;i<256;i++)require(compiledNative(i)==(referenceNative(i)^0x13579bdf),"compiled/native transition");
        lastChecks=258;return 1;
    }
    private static WeakReference<Object> disposable() { return new WeakReference<Object>(new byte[65536]); }
    public static int gc() {
        Object[] roots=new Object[2];Holder holder=new Holder();roots[0]=holder;
        for(int i=0;i<8192;i++){fpSeed=i;sink=compiledGcFrame(roots,false);}
        ensureCompiled(9);fpSeed=37;
        System.gc();
        barrierOwnerOld=HOST?0:(nativeIsOld(holder)?1:0);
        require(HOST||barrierOwnerOld==1,"owner actually in SerialGC old generation");
        holder.current=null;require(compiledObjects(holder,64)==31L*63L*64L/2+7L*64L,"compiled reference store");
        barrierValueYoung=HOST?0:(nativeIsYoung(holder.current)?1:0);
        require(HOST||barrierValueYoung==1,"stored object actually young");
        youngBefore=HOST?-1:nativeYoungCollections();youngAfter=youngBefore;fullBefore=HOST?-1:nativeFullCollections();pressureBytes=0;
        if(!HOST)while(youngAfter==youngBefore&&pressureBytes<33554432L){
            byte[] pressure=new byte[131072];pressure[0]=17;pressureSink=pressure;pressureBytes+=pressure.length;sink=pressure[0];youngAfter=nativeYoungCollections();
        }
        pressureSink=null;
        fullAfter=HOST?-1:nativeFullCollections();
        require(HOST||youngAfter>youngBefore,"bounded actual young collection");
        require(HOST||fullBefore==fullAfter,"no full collection masking minor-GC barrier proof");
        int beforeCount=0;long beforeSum=0;for(Node p=holder.current;p!=null;p=p.next){beforeCount++;beforeSum+=p.value;}
        require(beforeCount==64&&beforeSum==31L*63L*64L/2+7L*64L,"old-to-young chain survives minor collection");
        WeakReference<Object> weak=disposable();
        int crossed=compiledGcFrame(roots,true);
        for(int i=0;i<8&&weak.get()!=null;i++){byte[] pressure=new byte[131072];sink=pressure.length;System.gc();}
        int bits=0;
        if(weak.get()==null)bits|=1;
        if(roots[0]==holder&&((Node)roots[1]).value==0x71ac35)bits|=2;
        int count=0;for(Node n=holder.current;n!=null;n=n.next)count++;
        if(count==64)bits|=4;
        if(crossed==(referenceNative(0x71ac35)^0x13579bdf))bits|=8;
        if(!HOST&&barrierOwnerOld==1&&barrierValueYoung==1&&youngAfter>youngBefore&&fullBefore==fullAfter)bits|=16;
        require(bits==(HOST?15:31),"weak/strong/barrier/compiled frame GC");lastChecks=5;return bits;
    }
    public static int threads() throws Exception {
        final ThreadState state=new ThreadState();
        for(int i=0;i<8192;i++)compiledWorker(state,0,false);
        ensureCompiled(11,12);
        state.count=0;state.value0=state.value1=0;
        Thread[] workers=new Thread[2];
        try {
        for(int i=0;i<2;i++) { final int id=i; workers[i]=new Thread(new Runnable(){public void run(){try{compiledWorker(state,id,true);}catch(Throwable t){state.failure=t;state.release=true;}}},"C1-validation-"+i);workers[i].setDaemon(true);workers[i].start(); }
        long deadline=System.nanoTime()+5_000_000_000L;
        while((state.ready!=2||state.heartbeat0==0||state.heartbeat1==0)&&state.failure==null&&System.nanoTime()<deadline)Thread.yield();
        require(state.ready==2&&state.heartbeat0>0&&state.heartbeat1>0&&state.failure==null,"compiled workers ready and progressing");
        workerBefore0=state.heartbeat0;workerBefore1=state.heartbeat1;
        concurrentGcBefore=HOST?-1:nativeCollections();
        System.gc(); // stop compiled workers in a live loop at a safepoint
        concurrentGcAfter=HOST?-1:nativeCollections();
        require(HOST||concurrentGcAfter>concurrentGcBefore,"actual concurrent collection count");
        deadline=System.nanoTime()+5_000_000_000L;
        while((state.heartbeat0<=workerBefore0||state.heartbeat1<=workerBefore1)&&state.failure==null&&System.nanoTime()<deadline)Thread.yield();
        workerAfter0=state.heartbeat0;workerAfter1=state.heartbeat1;
        require(workerAfter0>workerBefore0&&workerAfter1>workerBefore1,"compiled worker progress after GC");
        state.release=true;
        for(Thread worker:workers){worker.join(5000);require(!worker.isAlive(),"compiled worker completion");}
        require(state.failure==null&&state.count==65536,"synchronized compiled worker count");
        for(int id=0;id<2;id++){long expected=0;for(int i=0;i<32768;i++)expected+=referenceInt(i+id,i*17);require((id==0?state.value0:state.value1)==expected,"compiled worker checksum");}
        lastChecks=8;return 1;
        } finally {
            // Preserve the original assertion/exception while releasing and
            // boundedly joining any worker started before an early failure.
            state.release=true;
            for(Thread worker:workers)if(worker!=null&&worker.isAlive())try{worker.join(1000);}catch(InterruptedException cleanup){Thread.currentThread().interrupt();}
        }
    }
    public static int benchmark() {
        for(int i=0;i<8192;i++)sink=compiledWork(16,i);
        ensureCompiled(13);
        if(!HOST)require(nativeStatus(15)==1,"reference loop remains interpreted");
        for(int i=0;i<16;i++)sink=interpretedWork(16,i);
        compiledNs=interpretedNs=benchmarkChecksum=0;compiledMinNs=interpretedMinNs=Long.MAX_VALUE;compiledMaxNs=interpretedMaxNs=0;
        final int n=65536;
        for(int r=0;r<5;r++) {
            int seed=1234+r;long c,i,cn,in,start;
            if((r&1)==0){start=System.nanoTime();c=compiledWork(n,seed);cn=System.nanoTime()-start;start=System.nanoTime();i=interpretedWork(n,seed);in=System.nanoTime()-start;}
            else{start=System.nanoTime();i=interpretedWork(n,seed);in=System.nanoTime()-start;start=System.nanoTime();c=compiledWork(n,seed);cn=System.nanoTime()-start;}
            require(c==i&&c==referenceWork(n,seed)&&cn>0&&in>0,"paired loop correctness/timing");
            sink=c;benchmarkChecksum+=c;compiledNs+=cn;interpretedNs+=in;
            compiledMinNs=Math.min(compiledMinNs,cn);interpretedMinNs=Math.min(interpretedMinNs,in);compiledMaxNs=Math.max(compiledMaxNs,cn);interpretedMaxNs=Math.max(interpretedMaxNs,in);
        }
        lastChecks=5;return 1;
    }
    public static void main(String[] args) throws Exception {
        String[] names={"baseline","numbers","exceptions","objects","gc","threads","benchmark"};
        int[] result={baseline(),numbers(),exceptions(),objects(),gc(),threads(),benchmark()};
        for(int i=0;i<result.length;i++)require(result[i]==(i==4?(HOST?15:31):1),"host stage result");
        System.out.println("C1_EXPANDED_HOST {\"stages\":7,\"checksum\":"+benchmarkChecksum+",\"compiledNs\":"+compiledNs+",\"interpretedNs\":"+interpretedNs+",\"hostReference\":"+HOST+",\"targetNativeInspection\":false}");
    }
}
