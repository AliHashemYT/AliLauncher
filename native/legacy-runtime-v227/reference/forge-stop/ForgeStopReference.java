import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import org.ps4java.legacy.LegacyForgeShutdown;
import net.minecraft.server.MinecraftServer;
public class ForgeStopReference {
 public static final class World{final MinecraftServer server;World(MinecraftServer s){server=s;}public MinecraftServer func_73046_m(){return server;}}
 private static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args)throws Exception{
  CountDownLatch release=new CountDownLatch(1);AtomicInteger calls=new AtomicInteger();
  Thread owner=new Thread(()->{try{release.await();}catch(InterruptedException e){throw new AssertionError(e);}},"Original fake server");owner.start();
  FutureTask<Integer> original=new FutureTask<>(()->calls.incrementAndGet());MinecraftServer server=new MinecraftServer(owner);AtomicBoolean returned=new AtomicBoolean(),interruptPreserved=new AtomicBoolean();
  Thread waiter=new Thread(()->{check((int)LegacyForgeShutdown.await(original,server)==1);interruptPreserved.set(Thread.currentThread().isInterrupted());returned.set(true);});waiter.start();
  Thread.sleep(250);check(calls.get()==0&&!returned.get());waiter.interrupt();Thread.sleep(100);check(calls.get()==0);
  release.countDown();owner.join(2000);waiter.join(2000);check(!owner.isAlive()&&!waiter.isAlive()&&returned.get()&&interruptPreserved.get()&&calls.get()==1);
  check((int)LegacyForgeShutdown.await(original,server)==1&&calls.get()==1);
  FutureTask<Integer> fails=new FutureTask<>(()->{throw new IllegalStateException("original task failure");});boolean caught=false;try{LegacyForgeShutdown.await(fails,server);}catch(RuntimeException e){caught=e.getCause() instanceof IllegalStateException;}check(caught);
  Thread ownThread=Thread.currentThread();AtomicInteger ownCalls=new AtomicInteger();MinecraftServer ownServer=new MinecraftServer(Thread.currentThread());
  FutureTask<Integer> complete=new FutureTask<>(()->ownCalls.incrementAndGet());complete.run();
  if(args.length>0&&args[0].equals("old")){
   boolean reproduced=false;try{LegacyForgeShutdown.await(complete,ownServer);}catch(IllegalStateException e){reproduced=e.getMessage().contains("Cannot validate Forge server owner");}
   check(reproduced);System.out.println("FORGE_STOP_225_OWNER_THREAD_FAILURE_REPRODUCED");return;
  }
  check((int)LegacyForgeShutdown.await(complete,ownServer)==1&&ownCalls.get()==1);
  FutureTask<Integer> pendingOwn=new FutureTask<>(()->{check(Thread.currentThread()==ownThread);return ownCalls.incrementAndGet();});
  check((int)LegacyForgeShutdown.await(pendingOwn,ownServer)==2&&ownCalls.get()==2);
  check((int)LegacyForgeShutdown.await(pendingOwn,ownServer)==2&&ownCalls.get()==2);
  boolean invalid=false;try{LegacyForgeShutdown.await(original,new MinecraftServer(null));}catch(IllegalStateException e){invalid=true;}check(invalid);
  CountDownLatch ready=new CountDownLatch(1),finish=new CountDownLatch(1);AtomicInteger boundaries=new AtomicInteger();AtomicReference<MinecraftServer> live=new AtomicReference<>();AtomicReference<FutureTask<Integer>> stop=new AtomicReference<>();
  Thread working=new Thread(()->{try{ready.countDown();finish.await();for(int unit=0;unit<1000;unit++){boundaries.incrementAndGet();if(LegacyForgeShutdown.worldCheckpoint(new World(live.get())))break;}}catch(Throwable t){throw new AssertionError(t);}},"Busy fake chunk server");
  MinecraftServer busy=new MinecraftServer(working);live.set(busy);FutureTask<Integer> command=new FutureTask<>(()->{check(Thread.currentThread()==working);return 77;});stop.set(command);working.start();ready.await();AtomicBoolean awaited=new AtomicBoolean();Thread quit=new Thread(()->{check((int)LegacyForgeShutdown.await(command,busy)==77);awaited.set(true);});quit.start();Thread.sleep(100);check(!awaited.get()&&!command.isDone());finish.countDown();working.join(2000);quit.join(2000);check(awaited.get()&&boundaries.get()==1);
  java.lang.reflect.Field requested=LegacyForgeShutdown.class.getDeclaredField("requested");requested.setAccessible(true);Object request=requested.get(null);java.lang.reflect.Field reference=request.getClass().getDeclaredField("server");check(reference.getType()==java.lang.ref.WeakReference.class);
  System.out.println("FORGE_STOP_COOPERATIVE_BOUNDARY_PASS original_task_on_owner=true unrelated_live_work_not_run_by_waiter=true first_complete_unit_quit=true");
  System.out.println("FORGE_STOP_REFERENCE_PASS no_work_while_owner_live=true original_task_exactly_once=true interrupt_preserved=true failure_propagated=true invalid_owner_rejected=true completed_owner_thread_pass=true pending_owner_thread_exactly_once=true");
 }
}
