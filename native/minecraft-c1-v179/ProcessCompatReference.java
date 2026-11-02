import java.io.*;
import java.nio.file.*;
import java.util.*;
public class ProcessCompatReference {
 interface Operation { void run() throws Exception; }
 static int checks;
 static void unavailable(Operation call) throws Exception {
  try {call.run();throw new AssertionError("unsupported process reported success");}
  catch(IOException expected) {if(!expected.getMessage().contains("Orbis external applications are unavailable"))throw expected;checks++;}
 }
 public static void main(String[] args) throws Exception {
  if(args[0].equals("Orbis")) {
   for(int i=0;i<4;i++) {
    unavailable(()->new ProcessBuilder("xdg-open","/data/a screenshot.png").start());
    unavailable(()->Runtime.getRuntime().exec(new String[]{"open","file:///data/screenshots/a%20b.png"}));
    unavailable(()->ProcessBuilder.startPipeline(List.of(new ProcessBuilder("unavailable"))));
   }
   try {new ProcessBuilder(List.of()).start();throw new AssertionError();}catch(IndexOutOfBoundsException expected){checks++;}
   try {new ProcessBuilder("bad\0command").start();throw new AssertionError();}catch(IOException expected){checks++;}
   Path p=Files.createTempFile("preserved-screenshot", ".png");byte[] bytes={1,2,3,4};Files.write(p,bytes);
   unavailable(()->new ProcessBuilder("xdg-open",p.toString()).start());
   if(!Arrays.equals(bytes,Files.readAllBytes(p)))throw new AssertionError("file changed");Files.delete(p);checks++;
  } else {
   Process p=new ProcessBuilder(Path.of(System.getProperty("java.home"),"bin/java.exe").toString(),"-version").redirectErrorStream(true).start();p.getInputStream().readAllBytes();if(p.waitFor()!=0)throw new AssertionError();checks++;
  }
  System.out.println("PROCESS_COMPAT_PASS checks="+checks);
 }
}
