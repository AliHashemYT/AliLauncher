package org.ps4java.launch;

import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.jar.*;
import sun.misc.Unsafe;

/** Genuine pinned Sodium methods over a CPU CommandList with checked byte stores.
 * This tests ownership/offsets/failure rollback, not OpenGL, GPU pixels or PS4 performance. */
public final class GraphicsReference {
 static final Unsafe unsafe;
 static{try{Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);unsafe=(Unsafe)f.get(null);}catch(Exception e){throw new ExceptionInInitializerError(e);}}
 static void check(boolean p,String message){if(!p)throw new AssertionError(message);}
 static Object invoke(Method m,Object o,Object...a)throws Throwable{try{return m.invoke(o,a);}catch(InvocationTargetException e){throw e.getCause();}}
 static Method method(Class<?> c,String n,Class<?>...a)throws Exception{Method m=c.getDeclaredMethod(n,a);m.setAccessible(true);return m;}
 static Field field(Class<?> c,String n)throws Exception{Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
 static class SodiumLoader extends URLClassLoader {
  SodiumLoader(Path jar)throws Exception{super(new URL[]{jar.toUri().toURL()},GraphicsReference.class.getClassLoader());}
  protected Class<?> findClass(String n)throws ClassNotFoundException{
   String resource=n.replace('.','/')+".class";
   try(InputStream input=findResource(resource).openStream()){
    byte[] bytes=input.readAllBytes();byte[] patched=GraphicsPatches.transform(n,bytes,bytes);return defineClass(n,patched,0,patched.length);
   }catch(IOException e){throw new ClassNotFoundException(n,e);}
  }
 }
 static class Commands implements InvocationHandler {
  final Class<?> mutable;final IdentityHashMap<Object,byte[]> stores=new IdentityHashMap<>();final Set<Object> created=Collections.newSetFromMap(new IdentityHashMap<>());int failAllocate,failCopy,copies,deleted;
  Commands(Class<?> mutable){this.mutable=mutable;}
  public Object invoke(Object proxy,Method m,Object[] a)throws Throwable{
   switch(m.getName()){
    case "createMutableBuffer":Object result=unsafe.allocateInstance(mutable);created.add(result);return result;
    case "allocateStorage":if(failAllocate-->0)throw new IllegalStateException("Injected allocation failure");stores.put(a[0],new byte[((Number)a[1]).intValue()]);return null;
    case "copyBufferSubData":if(failCopy-->0)throw new IllegalStateException("Injected copy failure");copies++;System.arraycopy(stores.get(a[0]),((Number)a[2]).intValue(),stores.get(a[1]),((Number)a[3]).intValue(),((Number)a[4]).intValue());return null;
    case "deleteBuffer":check(created.remove(a[0]),"Double delete");stores.remove(a[0]);deleted++;return null;
    case "close":case "flush":return null;
    default:throw new AssertionError("Unexpected GPU command "+m.getName());
   }
  }
 }
 public static void main(String[] args)throws Throwable {
  try(SodiumLoader l=new SodiumLoader(Path.of(args[0]))){String prefix="me.jellysquid.mods.sodium.client.";
   Class<?> arenaClass=Class.forName(prefix+"gl.arena.AsyncBufferArena",true,l),cmd=Class.forName(prefix+"gl.device.CommandList",true,l),staging=Class.forName(prefix+"gl.arena.staging.StagingBuffer",true,l),mutable=Class.forName(prefix+"gl.buffer.GlMutableBuffer",true,l);
   Commands memory=new Commands(mutable);Object commands=java.lang.reflect.Proxy.newProxyInstance(l,new Class<?>[]{cmd},memory);
   Object arena=arenaClass.getConstructor(cmd,int.class,staging).newInstance(commands,4096,null);
   Method alloc=method(arenaClass,"alloc",int.class),resize=method(arenaClass,"resize",cmd,int.class);Field buffer=field(arenaClass,"arenaBuffer"),capacity=field(arenaClass,"capacity");
   List<Object> segments=new ArrayList<>();
   for(int i=0;i<32;i++){Object s=invoke(alloc,arena,64);segments.add(s);int offset=(int)s.getClass().getMethod("getOffset").invoke(s);Arrays.fill(memory.stores.get(buffer.get(arena)),offset,offset+64,(byte)(i+1));}
   for(int i=0;i<32;i+=3){segments.get(i).getClass().getMethod("delete").invoke(segments.get(i));segments.set(i,null);}
   Object old=buffer.get(arena);int[] oldOffsets=new int[32];for(int i=0;i<32;i++)if(segments.get(i)!=null)oldOffsets[i]=(int)segments.get(i).getClass().getMethod("getOffset").invoke(segments.get(i));
   memory.failAllocate=1;try{invoke(resize,arena,commands,8192);throw new AssertionError("Failed allocation accepted");}catch(IllegalStateException expected){}
   check(buffer.get(arena)==old&&capacity.getInt(arena)==4096&&memory.copies==0&&memory.stores.containsKey(old),"Allocation failure destroyed original arena");
   memory.failCopy=1;try{invoke(resize,arena,commands,8192);throw new AssertionError("Failed copy accepted");}catch(IllegalStateException expected){}
   check(buffer.get(arena)==old&&capacity.getInt(arena)==4096&&memory.stores.size()==1,"Copy failure leaked replacement or committed it");
   for(int i=0;i<32;i++)if(segments.get(i)!=null)check(oldOffsets[i]==(int)segments.get(i).getClass().getMethod("getOffset").invoke(segments.get(i)),"Offsets changed on failed transaction");
   invoke(resize,arena,commands,8192);check(buffer.get(arena)!=old&&!memory.stores.containsKey(old)&&memory.stores.size()==1,"Successful transfer ownership");
   for(int i=0;i<32;i++)if(segments.get(i)!=null){int offset=(int)segments.get(i).getClass().getMethod("getOffset").invoke(segments.get(i));for(int b=0;b<64;b++)check(memory.stores.get(buffer.get(arena))[offset+b]==(byte)(i+1),"Corrupted compacted mesh data");}
   invoke(method(arenaClass,"checkAssertions0"),arena);
   int before=memory.stores.size();try{invoke(resize,arena,commands,1);throw new AssertionError("Size validation skipped");}catch(UnsupportedOperationException expected){}check(memory.stores.size()==before,"Invalid size allocated storage");
   Object increment=field(arenaClass,"resizeIncrement").get(arena);check(increment.equals(1024),"Pinned growth increment adjustment");
   System.out.println("SODIUM_ARENA_REFERENCE_PASS genuineConstructor=true genuineSegmentObjects=true allocationFailurePreservesOld=true copyFailureRestoresOffsets=true sentinelBytesPreserved=true runningGpu=false "+SodiumArena.snapshot());
  }
 }
}
