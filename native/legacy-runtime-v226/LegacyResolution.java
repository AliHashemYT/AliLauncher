package org.ps4java.legacy;
import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.Properties;

/** Legacy-only initial 1080p policy and render-thread F8 recovery through Minecraft's own resize. */
public final class LegacyResolution {
 private static Path setting;private static boolean held;
 private LegacyResolution(){}
 public static int[] prepare(Path game)throws IOException {
  setting=game.resolve("config/orbiscraft-legacy-display.ini");LegacyOptiFine.safe(setting);Properties p=new Properties();int w=1920,h=1080;
  if(Files.exists(setting,LinkOption.NOFOLLOW_LINKS)){if(!Files.isRegularFile(setting,LinkOption.NOFOLLOW_LINKS)||Files.size(setting)>1024)throw new IOException("Invalid legacy display policy");try(InputStream in=Files.newInputStream(setting)){p.load(in);}try{w=Integer.parseInt(p.getProperty("width"));h=Integer.parseInt(p.getProperty("height"));}catch(RuntimeException e){throw new IOException("Invalid legacy display dimensions");}if(!LegacyPlatform.supported(w,h))throw new IOException("Unsupported legacy display dimensions");}
  System.setProperty("ps4java.legacy.width",Integer.toString(w));System.setProperty("ps4java.legacy.height",Integer.toString(h));
  // Vanilla's options override the CLI. Migrate only these display fields once, with backup.
  if(!Files.exists(setting,LinkOption.NOFOLLOW_LINKS)){
   Path options=game.resolve("options.txt");LegacyOptiFine.safe(options);
   if(Files.exists(options,LinkOption.NOFOLLOW_LINKS)){if(!Files.isRegularFile(options,LinkOption.NOFOLLOW_LINKS)||Files.size(options)>262144)throw new IOException("Invalid legacy options");byte[] before=Files.readAllBytes(options);String text=new String(before,java.nio.charset.StandardCharsets.UTF_8);if(!java.util.Arrays.equals(before,text.getBytes(java.nio.charset.StandardCharsets.UTF_8)))throw new IOException("Invalid legacy options encoding");String after=text;for(String key:new String[]{"overrideWidth","overrideHeight"})after=after.replaceAll("(?m)^"+key+":[^\\r\\n]*",key+":"+(key.endsWith("Width")?w:h));
    if(!after.equals(text)){Path backup=game.resolve("config/options-before-1080-2.19.txt");LegacyOptiFine.safe(backup);if(!Files.exists(backup,LinkOption.NOFOLLOW_LINKS))Files.write(backup,before,StandardOpenOption.CREATE_NEW);else if(!java.util.Arrays.equals(Files.readAllBytes(backup),before))throw new IOException("Display backup already differs");atomic(options,after);}}
   save(w,h);
  }
  System.out.println("LEGACY189_DISPLAY initial="+w+"x"+h+" recovery=F8_original_Minecraft_resize");return new int[]{w,h};
 }
 private static void atomic(Path file,String text)throws IOException {Path temp=Files.createTempFile(file.getParent(),"legacy-display-",".pending");try{Files.writeString(temp,text);try(var c=java.nio.channels.FileChannel.open(temp,StandardOpenOption.WRITE)){c.force(true);}Files.move(temp,file,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}finally{Files.deleteIfExists(temp);}}
 private static void save(int w,int h)throws IOException {if(setting!=null)atomic(setting,"schema=1\nwidth="+w+"\nheight="+h+"\n");}
 public static void frame(Object minecraft){boolean down=LegacyPlatform.keyDown(66);boolean recover=down&&!held;held=down;if(!recover)return;try{
  Class<?> mc=minecraft.getClass(),display=Class.forName("org.lwjgl.opengl.Display",true,mc.getClassLoader()),mode=Class.forName("org.lwjgl.opengl.DisplayMode",true,mc.getClassLoader());
  Field fullscreen=mc.getDeclaredField("T");fullscreen.setAccessible(true);fullscreen.setBoolean(minecraft,false);Object options=mc.getField("t").get(minecraft);options.getClass().getField("s").setBoolean(options,false);
  for(String n:new String[]{"ah","ai"}){Field f=mc.getDeclaredField(n);f.setAccessible(true);f.setInt(minecraft,n.equals("ah")?1280:720);}
  options.getClass().getField("B").setInt(options,1280);options.getClass().getField("C").setInt(options,720);
  display.getMethod("setFullscreen",boolean.class).invoke(null,false);display.getMethod("setDisplayMode",mode).invoke(null,mode.getConstructor(int.class,int.class).newInstance(1280,720));
  Method resize=mc.getDeclaredMethod("a",int.class,int.class);resize.setAccessible(true);resize.invoke(minecraft,1280,720);save(1280,720);
  System.out.println("LEGACY189_DISPLAY F8_recovery_completed Minecraft_framebuffer=1280x720 next_launch=1280x720");
 }catch(ReflectiveOperationException|IOException e){throw new IllegalStateException("Legacy display recovery failed",e);}}
}
