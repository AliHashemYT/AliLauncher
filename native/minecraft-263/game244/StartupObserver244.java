/* AliLauncher — created and maintained by AliHashemYT.
 * Bounded startup observations only. Never stops the game or logs arguments,
 * thread names, account data, source paths or exception messages.
 */
package org.alilauncher.port263;
import java.io.PrintStream;
import java.util.Map;
public final class StartupObserver244 implements Runnable {
    private static volatile boolean active;
    private static Thread observer,watched;
    private static PrintStream capturedOutput;
    private StartupObserver244(){}
    public static synchronized void start(){
        if(observer!=null)return;capturedOutput=System.out;watched=Thread.currentThread();active=true;
        observer=new Thread(new StartupObserver244(),"AliLauncher startup observer");observer.setDaemon(true);observer.start();
    }
    public static synchronized void stop(){active=false;if(observer!=null)observer.interrupt();}
    private static String safe(String value){
        StringBuilder b=new StringBuilder();for(int i=0;i<value.length()&&b.length()<160;i++){char c=value.charAt(i);if(Character.isLetterOrDigit(c)||c=='.'||c=='$'||c=='_'||c=='/'||c=='-')b.append(c);else b.append('?');}return b.toString();
    }
    public static void snapshot(Thread main,PrintStream sink){
        Map<Thread,StackTraceElement[]> traces=Thread.getAllStackTraces();StringBuilder text=new StringBuilder("ALI244_THREAD_SNAPSHOT_BEGIN total=").append(traces.size()).append('\n');int selected=0;
        for(Map.Entry<Thread,StackTraceElement[]> entry:traces.entrySet()){
            Thread thread=entry.getKey();StackTraceElement[] frames=entry.getValue();boolean include=thread==main;
            for(StackTraceElement frame:frames){String name=frame.getClassName();if(name.startsWith("net.minecraft.")||name.startsWith("com.mojang.")||name.startsWith("org.lwjgl."))include=true;}
            if(!include||selected>=24)continue;selected++;
            text.append("ALI244_THREAD id=").append(thread.threadId()).append(" state=").append(thread.getState()).append(" main=").append(thread==main).append('\n');
            for(int i=0;i<frames.length&&i<16;i++){StackTraceElement f=frames[i];text.append("ALI244_FRAME ").append(safe(f.getClassName())).append('#').append(safe(f.getMethodName())).append(" line=").append(f.getLineNumber()).append(" native=").append(f.isNativeMethod()).append('\n');}
        }
        text.append("ALI244_THREAD_SNAPSHOT_END selected=").append(selected);sink.println(text.toString());
    }
    public void run(){
        try{for(int i=0;i<4&&active;i++){Thread.sleep(i==0?60_000L:30_000L);if(!active)return;capturedOutput.println("ALI244_THREAD_SNAPSHOT_REQUEST index="+i);snapshot(watched,capturedOutput);}}
        catch(InterruptedException expected){Thread.currentThread().interrupt();}
        catch(Throwable failure){capturedOutput.println("ALI244_OBSERVER_FAILURE type="+safe(failure.getClass().getName()));}
        finally{capturedOutput.println("ALI244_OBSERVER_FINISHED");}
    }
}
