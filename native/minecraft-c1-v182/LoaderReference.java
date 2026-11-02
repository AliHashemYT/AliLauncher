package org.ps4java.launch;
import java.net.*;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.security.cert.Certificate;
public final class LoaderReference {
 public static void main(String[] args)throws Exception {
  Properties p=new Properties();try(Reader reader=Files.newBufferedReader(Path.of(args[0]))){p.load(reader);}
  int n=Integer.parseInt(p.getProperty("library.count"));URL[] urls=new URL[n+1];urls[0]=Path.of(p.getProperty("client")).toUri().toURL();for(int i=0;i<n;i++)urls[i+1]=Path.of(p.getProperty("library."+i)).toUri().toURL();
  try(URLClassLoader timed=ChunkProfileLoader.create(urls,LoaderReference.class.getClassLoader());URLClassLoader original=new URLClassLoader(urls,LoaderReference.class.getClassLoader())){
   boolean enabled=Boolean.getBoolean("ps4java.chunk.profile");if(enabled!=(timed instanceof ChunkProfileLoader))throw new AssertionError("Mode selection");int count=0;
   for(String name:new String[]{"net.minecraft.server.MinecraftServer","ddy","dhn","aii","dey","dfe","dfd","dec"}){
    Class<?> c=Class.forName(name,false,timed),old=Class.forName(name,false,original);if(c.getClassLoader()!=timed)throw new AssertionError("Loader shadowing");
    if(!Arrays.equals(c.getSigners(),old.getSigners()))throw new AssertionError("Signer mismatch");if(!c.getProtectionDomain().getCodeSource().getLocation().equals(old.getProtectionDomain().getCodeSource().getLocation()))throw new AssertionError("Code source");
    c.getDeclaredMethods();count++;
   }
   System.out.println("SIGNED_LOADER_REFERENCE_PASS classes="+count+" profile="+enabled+" certificate_and_code_source_preserved");
  }
 }
}
