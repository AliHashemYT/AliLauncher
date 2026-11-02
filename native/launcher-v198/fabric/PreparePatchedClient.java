package org.ps4java.fabric;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.jar.*;
import java.security.*;
import org.ps4java.launch.ChunkProfileLoader;
/** Private local derivative: validate signed originals, apply existing exact-hash Orbis patches
 * BEFORE Fabric's official-to-intermediary remapper and Mixin transformer run. */
public final class PreparePatchedClient {
 public static void main(String[] args)throws Exception {
  if(args.length!=2)throw new IllegalArgumentException("signed client and absent output");
  Path source=Path.of(args[0]).toRealPath(),target=Path.of(args[1]);
  if(Files.exists(target))throw new IOException("Refuse to overwrite derived client");
  List<String> patched=new ArrayList<>();int signed=0,classes=0;byte[] buffer=new byte[65536];
  try(JarFile input=new JarFile(source.toFile(),true);JarOutputStream output=new JarOutputStream(Files.newOutputStream(target,StandardOpenOption.CREATE_NEW))) {
   for(Enumeration<JarEntry> e=input.entries();e.hasMoreElements();) {
    JarEntry entry=e.nextElement();String name=entry.getName(),upper=name.toUpperCase(Locale.ROOT);
    if(upper.equals("META-INF/MANIFEST.MF")||upper.startsWith("META-INF/")&&(upper.endsWith(".SF")||upper.endsWith(".RSA")||upper.endsWith(".DSA")||upper.endsWith(".EC")||upper.startsWith("META-INF/SIG-")))continue;
    byte[] bytes;
    try(InputStream in=input.getInputStream(entry)){bytes=in.readAllBytes();}
    if(name.endsWith(".class")){
     classes++;if(entry.getCodeSigners()==null)throw new SecurityException("Unsigned original game class "+name);signed++;
     byte[] next=name.equals("enn.class")?InlineFabricHooks.apply(bytes):ChunkProfileLoader.instrumentIfPlanned(name.substring(0,name.length()-6),bytes);
     if(next!=null){bytes=next;patched.add(name);}
    }
    JarEntry copied=new JarEntry(name);copied.setTime(0);output.putNextEntry(copied);output.write(bytes);output.closeEntry();
   }
  }catch(Throwable failure){Files.deleteIfExists(target);throw failure;}
  if(signed<1000||patched.size()!=3) {Files.deleteIfExists(target);throw new SecurityException("Unexpected Orbis gameplay patch count: "+patched);}
  System.out.println("FABRIC_PRE_REMAP_PATCH {\"signedOriginalClasses\":"+signed+",\"patchedClasses\":"+patched.size()+",\"originalClientUnchanged\":true,\"derivedJarRedistributable\":false,\"classes\":\""+String.join(",",patched)+"\"}");
 }
}
