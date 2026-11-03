/* AliLauncher by AliHashemYT. Actual host JNI boundary and redaction tests. */
package org.alilauncher.port263;
import java.io.*;
import java.nio.charset.StandardCharsets;
public final class FailureReference247 {
    private static native int boundary(Throwable failure);
    private static int checks;
    private static void check(boolean value){checks++;if(!value)throw new AssertionError("Failure reference check "+checks);}
    public static void main(String[] args)throws Exception{
        System.load(args[0]);PrintStream before=System.err;ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        PrintStream captured=new PrintStream(bytes,true,StandardCharsets.UTF_8);System.setErr(captured);
        String privateText="synthetic-private-payload-account-path-and-argument";
        Throwable inner=new UnsatisfiedLinkError("'int sun.nio.ch.Net.socket0(boolean, boolean, boolean, boolean)'");
        inner.setStackTrace(new StackTraceElement[]{new StackTraceElement("sun.nio.ch.Net","socket0","Net.java",-2)});
        Throwable outer=new ExceptionInInitializerError(inner);
        check(boundary(outer)==0);
        check(boundary(new IOException(privateText))==0);
        check(boundary(new UnsatisfiedLinkError("cannot load /private/"+privateText))==0);
        Throwable[] chain=new Throwable[20];for(int i=19;i>=0;i--)chain[i]=new IllegalStateException(privateText,i==19?null:chain[i+1]);
        check(boundary(chain[0])==0);
        System.setErr(before);String text=bytes.toString(StandardCharsets.UTF_8);
        check(text.contains("type=java.lang.ExceptionInInitializerError"));check(text.contains("type=java.lang.UnsatisfiedLinkError"));
        check(text.contains("ALI247_UNRESOLVED_NATIVE signature='int sun.nio.ch.Net.socket0("));
        check(!text.contains(privateText));check(!text.contains("/private/"));check(!text.contains("depth=6"));
        check(text.lines().filter(l->l.equals("ALI247_FAILURE_END")).count()==4);
        check(!text.contains("Net.java"));check(text.contains("method=socket0 line=-2 native=true"));
        System.out.println("FAILURE247_REFERENCE_PASSED checks="+checks+" realHostJniPendingException=true errorsRemainFailures=true privateMessagesOmitted=true causesBounded=true nativeSignatureCaptured=true");
        if(args.length>1&&args[1].equals("public-https")&&NetworkStartup247.verify()!=0)throw new AssertionError("Public HTTPS returned no online metadata");
    }
}
