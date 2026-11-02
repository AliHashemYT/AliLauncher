package org.ps4java.legacy.reference;
import java.lang.reflect.*;import org.ps4java.legacy.LegacyForgeShutdown;
/** Host-only, test-agent callback. Never compiled or packaged into the production launcher. */
public final class ServerStopBarrier{
 public static volatile boolean armed,entered;public static void arm(){armed=true;}
 public static void enter(Object world){if(!armed)return;armed=false;entered=true;try{
  long start=System.nanoTime();Field f=LegacyForgeShutdown.class.getDeclaredField("requested");f.setAccessible(true);Object server=world.getClass().getMethod("func_73046_m").invoke(world);boolean found=false;
  while(System.nanoTime()-start<5_000_000_000L){Object r=f.get(null);if(r!=null){Field owner=r.getClass().getDeclaredField("server"),future=r.getClass().getDeclaredField("task");owner.setAccessible(true);future.setAccessible(true);if(((java.lang.ref.WeakReference<?>)owner.get(r)).get()==server&&!((java.util.concurrent.Future<?>)future.get(r)).isDone()){found=true;break;}}Thread.sleep(5);}
  if(!found)throw new AssertionError("No actual pending client quit future for this server");System.out.println("FORGE_REFERENCE BUSY_WORLD_QUIT_PENDING_OWNER_CHECKPOINT_NEXT");
 }catch(Exception e){throw new RuntimeException(e);}}
}
