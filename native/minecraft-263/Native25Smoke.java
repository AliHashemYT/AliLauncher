import java.lang.ScopedValue;
import java.util.*;
import java.util.concurrent.CompletableFuture;
/** Major-69 bytecode; invoked by the new PS4 JNI executable, never Java17. */
public final class Native25Smoke {
    private static native void stage(int phase);
    private static native int compiledStatus();
    static int arithmetic(int x){return (x*31+7)^(x>>>3);}
    public static long run(boolean requireC1) throws Exception {
        stage(101);
        if(Runtime.version().feature()!=25)throw new AssertionError("Java25 version gate");
        var image=java.nio.file.Path.of(System.getProperty("java.home"),"lib","modules");
        var attrs=java.nio.file.Files.readAttributes(image,java.nio.file.attribute.BasicFileAttributes.class);
        if(!attrs.isRegularFile()||attrs.size()!=25419480L)throw new AssertionError("real NIO image metadata");
        if(java.nio.file.Files.exists(java.nio.file.Path.of(System.getProperty("user.dir"),"not-present-ali25")))throw new AssertionError("missing path reported present");
        if(!java.nio.file.Files.isReadable(image))throw new AssertionError("real NIO read access");
        try(var listing=java.nio.file.Files.newDirectoryStream(image.getParent())){
            boolean found=false;for(var item:listing)if(item.getFileName().toString().equals("modules"))found=true;
            if(!found)throw new AssertionError("real NIO runtime directory enumeration");
        }
        System.err.println("ALI25_JAVA_STDERR_READY NIO_SIZE="+attrs.size());
        SequencedCollection<String> sequence=new ArrayList<>(List.of("one","two","three"));
        if(!sequence.reversed().getFirst().equals("three"))throw new AssertionError("SequencedCollection");
        var key=ScopedValue.<String>newInstance();
        if(!ScopedValue.where(key,"AliLauncher").call(key::get).equals("AliLauncher"))throw new AssertionError("ScopedValue");
        stage(102);
        long sum=0;for(int i=0;i<200000;i++)sum+=arithmetic(i);
        if(sum!=620003808096L)throw new AssertionError("arithmetic checksum "+sum);
        int status=compiledStatus();
        if(requireC1 ? status!=31 : status!=1)throw new AssertionError("compiled evidence flags="+status+" requireC1="+requireC1);
        stage(103);
        var answer=new CompletableFuture<Long>();
        Thread thread=new Thread(()->{long n=0;for(int i=0;i<100000;i++)n+=arithmetic(i);answer.complete(n);},"AliLauncher25-worker");
        thread.start();thread.join();if(answer.get()<=0)throw new AssertionError("worker result");
        stage(104);
        int zero=sequence.size()-3;
        try{int n=1/zero;throw new AssertionError(n);}catch(ArithmeticException expected){}
        byte[][] live=new byte[16][];for(int i=0;i<live.length;i++){live[i]=new byte[1024*1024];live[i][0]=(byte)i;}
        System.gc();for(int i=0;i<live.length;i++)if(live[i][0]!=(byte)i)throw new AssertionError("live-data GC");
        stage(105);
        return sum;
    }
}
