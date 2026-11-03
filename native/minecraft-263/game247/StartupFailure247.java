/* AliLauncher — created and maintained by AliHashemYT.
 * Bounded structural error evidence; no general messages, paths or arguments.
 */
package org.alilauncher.port263;
import java.io.PrintStream;
public final class StartupFailure247 {
    private static final PrintStream sink=System.err;
    private StartupFailure247(){}
    private static String identifier(String value){
        if(value==null)return "null";
        return value.length()<=192&&value.matches("[A-Za-z0-9_.$/-]+")?value:"redacted";
    }
    public static void report(Throwable failure,String stage){
        try {
            sink.println("ALI247_FAILURE_BEGIN stage="+identifier(stage));
            Throwable current=failure;Throwable[] seen=new Throwable[6];
            for(int depth=0;current!=null&&depth<seen.length;depth++){
                boolean repeated=false;for(int i=0;i<depth;i++)if(seen[i]==current)repeated=true;
                if(repeated)break;seen[depth]=current;
                sink.println("ALI247_CAUSE depth="+depth+" type="+identifier(current.getClass().getName()));
                StackTraceElement[] stack=current.getStackTrace();
                for(int i=0;i<stack.length&&i<16;i++){
                    StackTraceElement f=stack[i];sink.println("ALI247_FRAME class="+identifier(f.getClassName())+" method="+identifier(f.getMethodName())+" line="+f.getLineNumber()+" native="+f.isNativeMethod());
                }
                // The JVM's missing-native message contains a Java signature.
                // Accept only bounded JDK/LWJGL signatures. Library paths,
                // URLs, arbitrary error text and account fields are omitted.
                if(current.getClass()==UnsatisfiedLinkError.class){
                    String m=current.getMessage();
                    if(m!=null&&m.length()<=320&&m.matches("'?(?:void|boolean|byte|char|short|int|long|float|double|java\\.[A-Za-z0-9_.$]+(?:\\[\\])?) (?:java\\.|javax\\.|sun\\.|jdk\\.|org\\.lwjgl\\.)[A-Za-z0-9_.$]+\\([A-Za-z0-9_.$, \\[\\]]*\\)'?"))sink.println("ALI247_UNRESOLVED_NATIVE signature="+m);
                }
                current=current.getCause();
            }
            sink.println("ALI247_FAILURE_END");sink.flush();
        }catch(Throwable diagnosticFailure){sink.println("ALI247_FAILURE_REPORT_INCOMPLETE");}
    }
}
