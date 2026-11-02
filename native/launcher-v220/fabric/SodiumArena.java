package org.ps4java.launch;

import java.lang.reflect.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicLong;

/** Transactional growth of the exact upstream arena. No mesh/vertex/index data is altered. */
public final class SodiumArena {
 private static final AtomicLong resizes=new AtomicLong(),failures=new AtomicLong(),copyBytes=new AtomicLong(),resizeNs=new AtomicLong(),compactions=new AtomicLong(),paddingFallbacks=new AtomicLong();
 private static final Map<Object,Integer> arenas=Collections.synchronizedMap(new WeakHashMap<>());
 private static final ClassValue<Access> access=new ClassValue<>(){protected Access computeValue(Class<?> c){return new Access(c);}};
 static final class Access {
  final Field used,capacity,increment,buffer,head;final Method segments,transfers,assertions;
  final Class<?> segmentType;final Constructor<?> segment;final Method offset,setOffset,next,prev,setNext,setPrev,setFree;
  final Method create,allocate,copy,delete;final Object usage;final Field read,write,length;
  Access(Class<?> c){try{
   ClassLoader l=c.getClassLoader();String prefix="me.jellysquid.mods.sodium.client.";
   used=field(c,"used");capacity=field(c,"capacity");increment=field(c,"resizeIncrement");buffer=field(c,"arenaBuffer");head=field(c,"head");
   segments=method(c,"getUsedSegments");transfers=method(c,"buildTransferList",List.class,int.class);assertions=method(c,"checkAssertions");
   segmentType=Class.forName(prefix+"gl.arena.GlBufferSegment",false,l);
   Class<?> arena=Class.forName(prefix+"gl.arena.GlBufferArena",false,l);
   segment=segmentType.getConstructor(arena,int.class,int.class);
   offset=method(segmentType,"getOffset");setOffset=method(segmentType,"setOffset",int.class);
   next=method(segmentType,"getNext");prev=method(segmentType,"getPrev");setNext=method(segmentType,"setNext",segmentType);setPrev=method(segmentType,"setPrev",segmentType);setFree=method(segmentType,"setFree",boolean.class);
   Class<?> cmd=Class.forName(prefix+"gl.device.CommandList",false,l),mutable=Class.forName(prefix+"gl.buffer.GlMutableBuffer",false,l),buf=Class.forName(prefix+"gl.buffer.GlBuffer",false,l),usageType=Class.forName(prefix+"gl.buffer.GlBufferUsage",false,l);
   create=cmd.getMethod("createMutableBuffer");allocate=cmd.getMethod("allocateStorage",mutable,long.class,usageType);copy=cmd.getMethod("copyBufferSubData",buf,buf,long.class,long.class,long.class);delete=cmd.getMethod("deleteBuffer",buf);usage=usageType.getField("STATIC_DRAW").get(null);
   Class<?> transfer=Class.forName(prefix+"gl.arena.PendingBufferCopyCommand",false,l);read=field(transfer,"readOffset");write=field(transfer,"writeOffset");length=field(transfer,"length");
  }catch(ReflectiveOperationException e){throw new IllegalStateException("Unknown pinned Sodium arena API",e);}}
 }
 private static Field field(Class<?> c,String n)throws ReflectiveOperationException{Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
 private static Method method(Class<?> c,String n,Class<?>...p)throws ReflectiveOperationException{Method m=c.getDeclaredMethod(n,p);m.setAccessible(true);return m;}
 private static Object call(Method m,Object o,Object...a)throws Throwable{try{return m.invoke(o,a);}catch(InvocationTargetException e){throw e.getCause();}}
 public static void register(Object arena){try{Access a=access.get(arena.getClass());arenas.put(arena,MeshGrowth.quantum(a.capacity.getInt(arena),a.increment.getInt(arena)));}catch(IllegalAccessException e){throw new IllegalStateException(e);}}
 private static int quantum(Object arena){Integer value=arenas.get(arena);if(value==null)throw new IllegalStateException("Unregistered Sodium arena geometry");return value;}
 private static long spare(){
  long result=0;synchronized(arenas){for(Object o:arenas.keySet()){try{Access a=access.get(o.getClass());result+=Math.max(0,a.capacity.getInt(o)-a.used.getInt(o));}catch(IllegalAccessException e){throw new IllegalStateException(e);}}}return result;
 }
 public static void ensureCapacity(Object arena,Object commands,int incoming)throws Throwable{
  Access a=access.get(arena.getClass());int capacity=a.capacity.getInt(arena),used=a.used.getInt(arena);
  int quantum=quantum(arena);
  int minimum=MeshGrowth.minimum(capacity,used,incoming,a.increment.getInt(arena),quantum);
  int preferred=MeshGrowth.preferred(capacity,minimum,spare(),quantum);
  try{resize(arena,commands,preferred);}catch(IllegalStateException failure){
   // Speculative spare must never turn an otherwise fitting upload into a fatal
   // allocation. Only retry a checked allocation failure, not arbitrary errors.
   if(preferred==minimum||failure.getMessage()==null||!failure.getMessage().startsWith("Orbis GPU buffer allocation failed:"))throw failure;
   paddingFallbacks.incrementAndGet();resize(arena,commands,minimum);
  }
 }
 public static void resize(Object arena,Object commands,int size)throws Throwable {
  long started=System.nanoTime();
  Access a=access.get(arena.getClass());int used=a.used.getInt(arena);
  if(used>size)throw new UnsupportedOperationException("New capacity must be larger than used size");
  if(size%quantum(arena)!=0)throw new IllegalArgumentException("Unaligned Sodium arena capacity");
  Object old=a.buffer.get(arena),replacement=call(a.create,commands);
  List<?> segments=(List<?>)call(a.segments,arena);int[] offsets=new int[segments.size()];Object[] next=new Object[segments.size()],prev=new Object[segments.size()];
  for(int i=0;i<segments.size();i++){Object s=segments.get(i);offsets[i]=(int)call(a.offset,s);next[i]=call(a.next,s);prev[i]=call(a.prev,s);}
  boolean committed=false;
  try {
   // Allocate and validate BEFORE buildTransferList mutates original offsets.
   call(a.allocate,commands,replacement,(long)size,a.usage);
   List<?> transfers=(List<?>)call(a.transfers,arena,segments,size-used);
   long copied=0;for(Object t:transfers){call(a.copy,commands,old,replacement,(long)a.read.getInt(t),(long)a.write.getInt(t),(long)a.length.getInt(t));copied+=a.length.getInt(t);}
   Object head=a.segment.newInstance(arena,0,size-used);call(a.setFree,head,true);
   if(!segments.isEmpty()){call(a.setNext,head,segments.get(0));call(a.setPrev,segments.get(0),head);}
   call(a.delete,commands,old);
   if(size==a.capacity.getInt(arena))compactions.incrementAndGet();
   a.buffer.set(arena,replacement);a.capacity.setInt(arena,size);a.head.set(arena,head);committed=true;resizes.incrementAndGet();copyBytes.addAndGet(copied);
   call(a.assertions,arena);
  } finally {
   resizeNs.addAndGet(System.nanoTime()-started);
   if(!committed){
    for(int i=0;i<segments.size();i++){Object s=segments.get(i);call(a.setOffset,s,offsets[i]);call(a.setNext,s,next[i]);call(a.setPrev,s,prev[i]);}
    call(a.delete,commands,replacement);failures.incrementAndGet();
   }
  }
 }
 public static String snapshot(){
  long used=0,allocated=0;int count=0;
  // Called by the coarse observer, not by each task or frame. Weak ownership
  // avoids retaining released renderer regions just for telemetry.
  synchronized(arenas){for(Object o:arenas.keySet()){try{Access a=access.get(o.getClass());used+=a.used.getInt(o);allocated+=a.capacity.getInt(o);count++;}catch(IllegalAccessException ignored){}}}
  return "{\"arenas\":"+count+",\"usedBytes\":"+used+",\"allocatedBytes\":"+allocated+",\"resizes\":"+resizes.get()+",\"failedTransactions\":"+failures.get()+",\"copyBytes\":"+copyBytes.get()+",\"resizeWallNs\":"+resizeNs.get()+",\"sameCapacityCompactions\":"+compactions.get()+",\"paddingFallbacks\":"+paddingFallbacks.get()+",\"speculativeSpareBudgetBytes\":"+MeshGrowth.SPARE_BUDGET+",\"nonAtomicSnapshot\":true}";
 }
}
