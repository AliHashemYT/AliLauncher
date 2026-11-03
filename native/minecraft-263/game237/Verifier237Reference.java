/* AliLauncher by AliHashemYT. Host-only genuine native verifier reference. */
import java.nio.file.*;
public final class Verifier237Reference {
    private static native int verify(Class<?> klass,int major);
    private static native int count();
    private static native int checkRegistry();
    static final class BadLoader extends ClassLoader { Class<?> load(byte[] b){return defineClass(null,b,0,b.length);} }
    public static void main(String[] args)throws Exception {
        System.load(args[0]);if(checkRegistry()!=0)throw new AssertionError("Native registry route");
        String[] classes={"org.joml.Vector2f","org.joml.Vector3f","org.joml.Quaternionf","org.joml.Matrix4f"};
        for(String name:classes)if(verify(Class.forName(name,false,Verifier237Reference.class.getClassLoader()),46)!=1)throw new AssertionError(name);
        Thread[] workers=new Thread[4];Throwable[] failures=new Throwable[4];
        for(int i=0;i<4;i++){final int n=i;workers[i]=new Thread(()->{try{for(int j=0;j<4;j++)if(verify(Class.forName(classes[n],false,Verifier237Reference.class.getClassLoader()),46)!=1)throw new AssertionError("Concurrent native verification");}catch(Throwable t){failures[n]=t;}});workers[i].start();}
        for(Thread t:workers)t.join();for(Throwable failure:failures)if(failure!=null)throw new AssertionError(failure);
        if(count()!=20)throw new AssertionError("Verifier invocation count");
        boolean rejected=false;
        try{new BadLoader().load(Files.readAllBytes(Path.of(args[1]))).getDeclaredMethods();}catch(VerifyError expected){rejected=true;}
        if(!rejected)throw new AssertionError("Invalid legacy bytecode accepted");
        System.out.println("VERIFIER237_REFERENCE_PASSED genuineNativeCalls=20 legacyMajor=46 invalidLegacyClassRejected=true verificationEnabled=true hostOnly=true");
    }
}
