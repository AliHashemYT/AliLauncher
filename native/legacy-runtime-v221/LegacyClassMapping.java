package org.ps4java.legacy;
import java.util.*;
import org.objectweb.asm.*;
import org.objectweb.asm.commons.*;
/** Texture/skin image operations use the tested headless codec, never desktop AWT natives. */
public final class LegacyClassMapping {
 private static final Map<String,String> TYPES=new HashMap<>();
 static{for(String n:new String[]{"Image","Graphics","image/BufferedImage","image/RenderedImage","image/WritableRaster","image/DataBuffer","image/DataBufferInt","image/ImageObserver"})TYPES.put("java/awt/"+n,"org/ps4java/legacy/image/"+n.substring(n.lastIndexOf('/')+1));TYPES.put("javax/imageio/ImageIO","org/ps4java/legacy/image/ImageIO");}
 static{TYPES.put("java/awt/Toolkit","org/ps4java/legacy/clipboard/Toolkit");for(String n:new String[]{"Clipboard","ClipboardOwner","DataFlavor","StringSelection","Transferable","UnsupportedFlavorException"})TYPES.put("java/awt/datatransfer/"+n,"org/ps4java/legacy/clipboard/"+n);}
 public static byte[] transform(byte[] bytes){
  bytes=LegacyOptiFinePatches.transform(LegacyRepairs.transform(bytes));
  boolean needed=Boolean.getBoolean("ps4java.legacy.optifine")&&new String(bytes,java.nio.charset.StandardCharsets.ISO_8859_1).contains("java/awt/Dimension");String constants=new String(bytes,java.nio.charset.StandardCharsets.ISO_8859_1);for(String n:TYPES.keySet())if(constants.contains(n)){needed=true;break;}if(!needed)return bytes;
  ClassReader reader=new ClassReader(bytes);ClassWriter writer=new ClassWriter(0);reader.accept(new ClassRemapper(writer,new Remapper(){public String map(String n){return n.equals("java/awt/Dimension")&&Boolean.getBoolean("ps4java.legacy.optifine")?"org/ps4java/legacy/headless/Dimension":TYPES.getOrDefault(n,n);}}),0);return writer.toByteArray();
 }
}
