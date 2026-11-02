import java.lang.ScopedValue;
import java.util.*;
import java.util.concurrent.*;
/** Real Java 25 API/bytecode gate. PC execution is never console evidence. */
public final class Runtime25Smoke {
    private static final ScopedValue<String> RUN=ScopedValue.newInstance();
    static int arithmetic(int x){return (x*31+7)^(x>>>3);}
    public static void main(String[] args)throws Exception {
        if(Runtime.version().feature()!=25)throw new AssertionError("Java 25 required");
        long sum=0;for(int i=0;i<200000;i++)sum+=arithmetic(i);
        if(sum!=620003808096L)throw new AssertionError("checksum "+sum);
        SequencedCollection<String> items=new ArrayList<>(List.of("one","two","three"));
        if(!items.reversed().getFirst().equals("three"))throw new AssertionError("sequenced collection");
        String value=ScopedValue.where(RUN,"AliLauncher").call(()->RUN.get());
        if(!value.equals("AliLauncher"))throw new AssertionError("scoped value");
        var result=new CompletableFuture<Long>();
        Thread thread=new Thread(()->{long n=0;for(int i=0;i<100000;i++)n+=arithmetic(i);result.complete(n);},"runtime25-worker");
        thread.start();thread.join();if(result.get()<=0)throw new AssertionError("worker");
        try{int zero=args.length;int n=1/zero;throw new AssertionError(n);}catch(ArithmeticException expected){}
        byte[][] live=new byte[16][];for(int i=0;i<live.length;i++){live[i]=new byte[1024*1024];live[i][0]=(byte)i;}
        System.gc();for(int i=0;i<live.length;i++)if(live[i][0]!=(byte)i)throw new AssertionError("GC");
        System.out.println("RUNTIME25_SMOKE_OK feature=25 checksum="+sum+" platform="+System.getProperty("os.name"));
    }
}
