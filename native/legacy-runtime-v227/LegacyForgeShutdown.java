package org.ps4java.legacy;
import java.lang.reflect.*;
import java.util.concurrent.*;
/** Same orphan-task repair as the retained Vanilla path, for Forge's renamed server fields. */
public final class LegacyForgeShutdown {
 private LegacyForgeShutdown(){}
 private static volatile Request requested;
 private static final class Request{final java.lang.ref.WeakReference<Object> server;final Future<?> task;final Thread owner;final long at=System.nanoTime();Request(Object s,Future<?> f,Thread t){server=new java.lang.ref.WeakReference<>(s);task=f;owner=t;}}
 public static boolean checkpoint(Object server){
  Request r=requested;if(r==null||r.server.get()!=server||r.owner!=Thread.currentThread())return false;
  if(!r.task.isDone()){
   if(!(r.task instanceof FutureTask<?>))throw new IllegalStateException("Unexpected original Forge stop task type");
   ((FutureTask<?>)r.task).run();
   System.out.println("LEGACY189_FORGE_SHUTDOWN server_boundary_original_task latencyMs="+((System.nanoTime()-r.at)/1000000));
  }
  return true;
 }
 public static boolean worldCheckpoint(Object world){
  Request r=requested;if(r==null||r.owner!=Thread.currentThread())return false;
  try{java.lang.reflect.Method m=world.getClass().getMethod("func_73046_m");Object server=m.invoke(world);if(server!=r.server.get())return false;return checkpoint(server);}
  catch(ReflectiveOperationException e){throw new IllegalStateException("Unreviewed Forge world owner",e);}
 }

 public static Object await(Future<?> task,Object server){
  Thread owner=owner(server);boolean interrupted=false,recovered=false;
  if(owner!=Thread.currentThread()&&!task.isDone())requested=new Request(server,task,owner);
  // Minecraft executes scheduled work inline on its owning thread. A normal
  // disconnect can call this method from that thread with an already-completed
  // future; it must not be rejected as an invalid owner.
  if(!task.isDone()&&owner==Thread.currentThread()){
   if(!(task instanceof FutureTask<?>))throw new IllegalStateException("Unexpected Forge owner stop task type");
   ((FutureTask<?>)task).run();
  }
  try{for(;;)try{return task.get(100,TimeUnit.MILLISECONDS);}
   catch(InterruptedException e){interrupted=true;}
   catch(TimeoutException pending){
    if(!task.isDone()&&owner.getState()==Thread.State.TERMINATED){
     if(!(task instanceof FutureTask<?>))throw new IllegalStateException("Unexpected Forge stop task type");
     if(!recovered){System.out.println("LEGACY189_FORGE_SHUTDOWN original_orphan_task_after_owner_terminated");recovered=true;}
     ((FutureTask<?>)task).run();
    }
   }
   catch(ExecutionException e){Throwable c=e.getCause();if(c instanceof Error)throw (Error)c;throw new RuntimeException("Forge original stop task failed",c);}
  }finally{if(interrupted)Thread.currentThread().interrupt();}
 }
 private static Thread owner(Object server){
  try{
   Class<?> c=server.getClass();while(c!=null&&!c.getName().equals("net.minecraft.server.MinecraftServer"))c=c.getSuperclass();
   if(c==null)throw new ReflectiveOperationException("Forge MinecraftServer absent");Field found=null;
   for(Field f:c.getDeclaredFields())if(!Modifier.isStatic(f.getModifiers())&&f.getType()==Thread.class){if(found!=null)throw new ReflectiveOperationException("Ambiguous server thread");found=f;}
   if(found==null)throw new ReflectiveOperationException("Server thread absent");found.setAccessible(true);Thread t=(Thread)found.get(server);
   if(t==null)throw new ReflectiveOperationException("Invalid server owner");return t;
  }catch(ReflectiveOperationException e){throw new IllegalStateException("Cannot validate Forge server owner",e);}
 }
}
