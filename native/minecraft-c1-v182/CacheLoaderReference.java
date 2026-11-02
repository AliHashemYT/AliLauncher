package org.ps4java.launch;
import java.net.*;import java.nio.file.*;import java.util.*;import java.io.*;import java.lang.reflect.*;
public final class CacheLoaderReference {
 public static void main(String[] args)throws Exception {
  Properties p=new Properties();try(Reader r=Files.newBufferedReader(Path.of(args[0]))){p.load(r);}int n=Integer.parseInt(p.getProperty("library.count"));URL[] urls=new URL[n+3];urls[0]=Path.of(p.getProperty("client")).toUri().toURL();for(int i=0;i<n;i++)urls[i+1]=Path.of(p.getProperty("library."+i)).toUri().toURL();urls[n+1]=Path.of(args[1]).toUri().toURL();urls[n+2]=Path.of(args[2]).toUri().toURL();
  try(URLClassLoader loader=ChunkProfileLoader.create(urls,CacheLoaderReference.class.getClassLoader())){
   Thread.currentThread().setContextClassLoader(loader);
   for(String name:new String[]{"enn","enq$a","dcb","fmp$c$b","eim"}){Class<?> c=Class.forName(name,false,loader);c.getDeclaredMethods();}
   Class<?> mode=Class.forName("eng",true,loader),choice=Class.forName("enq$a",true,loader);Object[] values=mode.getEnumConstants();
   Constructor<?> ctor=choice.getConstructors()[0];Object safe=ctor.newInstance(List.of(values),List.of(values[0],values[1]),(java.util.function.BooleanSupplier)()->false,null,null);
   require(((List<?>)choice.getMethod("b").invoke(safe)).size()==2,"UI choices");Method validate=choice.getMethod("a",Object.class);require(((Optional<?>)validate.invoke(safe,values[1])).isPresent(),"Fancy allowed");require(((Optional<?>)validate.invoke(safe,values[2])).isEmpty(),"Fabulous rejected");
   Class.forName("org.ps4java.game.CacheReference",true,loader).getMethod("run",String.class).invoke(null,args[3]);System.out.println("GAME_PATCH_LOADER_PASS verifier_policy_actual_palette originalSignedJarUnmodified");
  }
 }
 static void require(boolean ok,String why){if(!ok)throw new AssertionError(why);}
}
