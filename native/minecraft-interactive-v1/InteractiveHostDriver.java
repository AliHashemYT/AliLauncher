import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import org.ps4java.launch.RealMinecraftStart;
/** Host-only controller closes a real window after proving interactive idle. */
public final class InteractiveHostDriver {
 public static void main(String[] args)throws Throwable {
  Path log=Path.of(args[1]),proof=Path.of(args[2]);
  Thread controller=new Thread(()->{try {
   long timeout=System.nanoTime()+240_000_000_000L,seen=0;
   while(System.nanoTime()<timeout){Thread.sleep(200);String text=Files.exists(log)?Files.readString(log):"";
    if(text.contains("interactive_title_kept_open_until_original_game_quit")){
     if(seen==0)seen=System.nanoTime();
     if(System.nanoTime()-seen<15_000_000_000L)continue;
     if(text.contains("diagnostic_normal_client_stop_requested")||text.contains("Stopping!"))throw new AssertionError("Premature stop");
     for(Thread thread:Thread.getAllStackTraces().keySet())if(thread.getName().equals("Render thread")){
      ClassLoader loader=thread.getContextClassLoader();Class<?> mc=Class.forName("enn",false,loader);Object client=mc.getMethod("N").invoke(null);
      Object window=mc.getMethod("aM").invoke(client);long handle=(Long)window.getClass().getMethod("i").invoke(window);
      Files.writeString(proof,"{\"interactiveIdleMs\":"+((System.nanoTime()-seen)/1_000_000L)+",\"hostWindowCloseInjected\":true,\"launcherStopRequested\":false}",StandardCharsets.UTF_8);
      Class.forName("org.lwjgl.glfw.GLFW",true,loader).getMethod("glfwSetWindowShouldClose",long.class,boolean.class).invoke(null,handle,true);
      return;
     }
    }
   }
   throw new AssertionError("Host interactive title deadline");
  }catch(Throwable error){error.printStackTrace();Runtime.getRuntime().halt(2);}},"Host-only window-close reference");
  controller.setDaemon(true);controller.start();RealMinecraftStart.main(new String[]{args[0],args[1]});
 }
}
