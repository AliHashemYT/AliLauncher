package org.ps4java.fabric;
import java.lang.management.*;
import java.util.*;
import jdk.internal.org.objectweb.asm.*;
/** Exercise real HotSpot class metadata exhaustion while retaining every class. */
public final class ClassSpaceReference {
 static final class Loader extends ClassLoader {
  Class<?> make(String name){ClassWriter writer=new ClassWriter(0);writer.visit(Opcodes.V17,Opcodes.ACC_PUBLIC,name.replace('.','/'),null,"java/lang/Object",null);writer.visitEnd();byte[] bytes=writer.toByteArray();return defineClass(name,bytes,0,bytes.length);}
 }
 public static void main(String[]args){
  Loader loader=new Loader();List<Class<?>> retained=new ArrayList<>();boolean oom=false;int wanted=38000;
  var pools=ManagementFactory.getMemoryPoolMXBeans(); // Resolve observer classes before exhaustion.
  try{for(int n=0;n<wanted;n++)retained.add(loader.make("metadata.Keep"+n));}
  catch(OutOfMemoryError e){if(!"Compressed class space".equals(e.getMessage()))throw e;oom=true;}
  long used=0,committed=0,max=0;
  for(MemoryPoolMXBean pool:pools)if(pool.getName().equals("Compressed Class Space")){var usage=pool.getUsage();used=usage.getUsed();committed=usage.getCommitted();max=usage.getMax();}
  if(args[0].equals("small")&&!oom)throw new AssertionError("Old limit not exercised");
  if(args[0].equals("larger")&&(oom||retained.size()!=wanted))throw new AssertionError("Larger limit failed");
  System.out.println("CLASS_SPACE_RESULT policy="+args[0]+" retained="+retained.size()+" oom="+oom+" classUsed="+used+" classCommitted="+committed+" classMax="+max+" physicalPS4=false");
 }
}
