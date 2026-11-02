import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import org.ps4java.legacy.LegacyForgeShutdown;
import net.minecraft.server.MinecraftServer;
public class ForgeStopReference {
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
  boolean invalid=false;try{LegacyForgeShutdown.await(original,new MinecraftServer(Thread.currentThread()));}catch(IllegalStateException e){invalid=true;}check(invalid);
  System.out.println("FORGE_STOP_REFERENCE_PASS no_work_while_owner_live=true original_task_exactly_once=true interrupt_preserved=true failure_propagated=true invalid_owner_rejected=true");
 }
}
