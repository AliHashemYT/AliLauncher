package org.ps4java.legacy.reference;
import java.nio.file.*;
import java.net.*;
import java.util.*;
import org.ps4java.legacy.*;
import org.ps4java.legacy.clipboard.*;
import org.ps4java.services.Json;
/** Exercise original game's real clipboard methods without desktop/datatransfer modules. */
public final class ClipboardReference {
 public static void main(String[]args)throws Exception{
  boolean absent=false;try{Class.forName("java.awt.datatransfer.Transferable");}catch(ClassNotFoundException expected){absent=true;}
  if(!absent)throw new AssertionError("Fixture must exclude desktop modules");
  Path root=Path.of(args[0]);Map<String,Object> plan=Json.object(Json.parse(Files.readString(root.resolve("shared/1.8.9/launch-plan.json"))));List<URL> urls=new ArrayList<>();
  for(int i=1;i<args.length;i++)urls.add(Path.of(args[i]).toUri().toURL());for(Object rel:Json.array(plan.get("classpath")))urls.add(root.resolve((String)rel).toUri().toURL());
  try(LegacyLoader loader=new LegacyLoader(urls.toArray(new URL[0]),ClipboardReference.class.getClassLoader())){
   Class<?> gui=Class.forName("axu",true,loader);java.lang.reflect.Method get=gui.getMethod("o"),set=gui.getMethod("e",String.class);
   String[] strings={"OrbisCraft copy/paste","line one\nline two","\u65e5\u672c\u8a9e \ud83c\udfae", "x".repeat(32768)};
   for(String value:strings){set.invoke(null,value);if(!value.equals(get.invoke(null)))throw new AssertionError("Original GuiScreen clipboard roundtrip failed");}
   Clipboard c=Toolkit.getDefaultToolkit().getSystemClipboard();int[] callbacks={0};ClipboardOwner owner=(clip,old)->{callbacks[0]++;clip.getContents(null);};c.setContents(new StringSelection("owned"),owner);c.setContents(new StringSelection("new"),null);if(callbacks[0]!=1)throw new AssertionError("Ownership callback");
   try{new StringSelection("s").getTransferData(new DataFlavor("application/x-file-list","unsupported"));throw new AssertionError("Unsupported transfer was advertised");}catch(UnsupportedFlavorException expected){}
   if(!"new".equals(get.invoke(null)))throw new AssertionError("Original game and bridge do not share storage");
   System.out.println("ORIGINAL_GUI_CLIPBOARD_PASS desktopModulesAbsent=true originalClass=axu actualCopyPaste=4 unicode=true unsupportedFlavorRejected=true ownerCallbackOutsideLock=true");
  }
 }
}
