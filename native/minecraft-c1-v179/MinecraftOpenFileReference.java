package org.ps4java.compat;
import java.nio.file.*;
import java.lang.reflect.*;
/** Calls every original signed Minecraft platform opener under the real checked failure. */
public class MinecraftOpenFileReference {
 public static void main(String[] args)throws Throwable {
  Path png=Files.createTempFile("original-minecraft-open-file-", ".png");
  byte[] data={ (byte)137,80,78,71,13,10,26,10 };Files.write(png,data);
  Class<?> os=Class.forName("ac$b");Method open=os.getMethod("a",java.io.File.class);int count=0;
  for(Object platform:os.getEnumConstants()) {
   try{open.invoke(platform,png.toFile());}catch(InvocationTargetException e){throw e.getCause();}
   if(!java.util.Arrays.equals(data,Files.readAllBytes(png)))throw new AssertionError("saved file changed");count++;
  }
  Files.delete(png);System.out.println("ORIGINAL_MINECRAFT_OPEN_FILE_PASS platformHandlers="+count);
 }
}
