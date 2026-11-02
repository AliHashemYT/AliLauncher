import java.nio.file.*;
import java.lang.reflect.*;
import java.util.concurrent.atomic.AtomicReference;
import org.ps4java.launch.RealMinecraftStart;
/** Host only: actual menu click, integrated world and the original quit path. */
public final class WorldHostDriver {
 public static void main(String[] args)throws Throwable {
  Path log=Path.of(args[1]),proof=Path.of(args[2]);
  Thread controller=new Thread(()->{try {
   long timeout=System.nanoTime()+540_000_000_000L,world=0,click=0;boolean clicked=false;
   while(System.nanoTime()<timeout){Thread.sleep(200);String text=Files.exists(log)?Files.readString(log):"";
    if(!text.contains("interactive_title_kept_open_until_original_game_quit"))continue;
    for(Thread thread:Thread.getAllStackTraces().keySet())if(thread.getName().equals("Render thread")){
     ClassLoader loader=thread.getContextClassLoader();Class<?> mc=Class.forName("enn",false,loader);Object client=mc.getMethod("N").invoke(null);
     if(!clicked){
      clicked=true;click=System.nanoTime();AtomicReference<Throwable> error=new AtomicReference<>();
      mc.getMethod("execute",Runnable.class).invoke(client,(Runnable)()->{try{
       Object screen=mc.getField("z").get(client);Class<?> base=Class.forName("euq",false,loader);Field width=base.getDeclaredField("g"),height=base.getDeclaredField("h");width.setAccessible(true);height.setAccessible(true);
       double x=width.getInt(screen)/2.0,y=height.getInt(screen)/4+58;
       screen.getClass().getMethod("a",double.class,double.class,int.class).invoke(screen,x,y,0);
      }catch(Throwable e){error.set(e);e.printStackTrace();}});
      Thread.sleep(1000);if(error.get()!=null)throw error.get();
     }
     boolean present=mc.getField("s").get(client)!=null&&mc.getField("t").get(client)!=null;
     if(present&&world==0)world=System.nanoTime();
     if(world!=0&&System.nanoTime()-world>=15_000_000_000L){
      Files.writeString(proof,"{\"actualMenuClickInjectedOnHost\":true,\"worldAndPlayerPresent\":true,\"menuClickToWorldMs\":"+((world-click)/1_000_000L)+",\"worldObservedMs\":"+((System.nanoTime()-world)/1_000_000L)+",\"originalWindowCloseRequested\":true}");
      Object window=mc.getMethod("aM").invoke(client);long handle=(Long)window.getClass().getMethod("i").invoke(window);
      Class.forName("org.lwjgl.glfw.GLFW",true,loader).getMethod("glfwSetWindowShouldClose",long.class,boolean.class).invoke(null,handle,true);return;
     }
    }
   }
   throw new AssertionError("Host world deadline; not a target gameplay timeout");
  }catch(Throwable error){error.printStackTrace();Runtime.getRuntime().halt(2);}},"Host-only world reference controller");
  controller.setDaemon(true);controller.start();RealMinecraftStart.main(new String[]{args[0],args[1]});
 }
}
