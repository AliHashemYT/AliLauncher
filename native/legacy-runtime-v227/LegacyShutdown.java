package org.ps4java.legacy;

import java.lang.reflect.Field;
import java.util.concurrent.*;

/** The original integrated-server stop task may be queued after its tick loop exits. */
public final class LegacyShutdown {
    private LegacyShutdown() {}
    public static Object await(Future<?> task,Object server) {
        Thread owner=serverThread(server);boolean interrupted=false,recovered=false;
        try {
            for(;;) {
                try { return task.get(100,TimeUnit.MILLISECONDS); }
                catch(InterruptedException retry){interrupted=true;}
                catch(TimeoutException pending) {
                    // Never run server work concurrently with the live server or skip saving.
                    // Minecraft's own scheduler runs tasks inline once shutdown begins. Here
                    // we require actual thread termination before completing an orphan task.
                    if(!task.isDone()&&owner!=null&&owner.getState()==Thread.State.TERMINATED) {
                        if(!(task instanceof FutureTask<?>))throw new IllegalStateException("Unexpected legacy shutdown task type");
                        if(!recovered){System.out.println("LEGACY189_SHUTDOWN orphan_stop_task_after_server_termination completing_original_task");recovered=true;}
                        ((FutureTask<?>)task).run();
                    }
                }
                catch(ExecutionException failed) {
                    Throwable cause=failed.getCause();
                    if(cause instanceof Error)throw (Error)cause;
                    throw new RuntimeException("Legacy integrated-server stop task failed",cause);
                }
            }
        } finally {if(interrupted)Thread.currentThread().interrupt();}
    }
    private static Thread serverThread(Object server) {
        try {
            Class<?> type=server.getClass();while(type!=null&&!type.getName().equals("net.minecraft.server.MinecraftServer"))type=type.getSuperclass();
            if(type==null)throw new ReflectiveOperationException("Original server class absent");
            Field field=type.getDeclaredField("aa");field.setAccessible(true);return (Thread)field.get(server);
        }catch(ReflectiveOperationException e){throw new IllegalStateException("Cannot validate legacy server thread",e);}
    }
}
