package org.ps4java.launch;

import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Genuine arenas + real vertex format and checked CPU address interpretation.
 * No GPU or physical PS4 rendering is simulated as a pass. */
public final class MeshAlignmentReference {
 static final String P="me.jellysquid.mods.sodium.client.";
 static final class ReplayLoader extends URLClassLoader {
  final Method transform;
  ReplayLoader(Path sodium,ClassLoader helpers)throws Exception{super(new URL[]{sodium.toUri().toURL()},helpers);transform=Class.forName("org.ps4java.launch.GraphicsPatches",true,helpers).getMethod("transform",String.class,byte[].class,byte[].class);}
  protected Class<?> findClass(String name)throws ClassNotFoundException{
   try(InputStream in=findResource(name.replace('.','/')+".class").openStream()){
    byte[] bytes=in.readAllBytes(),patched=(byte[])transform.invoke(null,name,bytes,bytes);return defineClass(name,patched,0,patched.length);
   }catch(Exception failure){throw new ClassNotFoundException(name,failure);}
  }
 }
 static void check(boolean value,String why){if(!value)throw new AssertionError(why);}
 static int replay(Path sodium,ClassLoader helpers,boolean candidate,boolean vertices)throws Throwable{
  try(ReplayLoader l=new ReplayLoader(sodium,helpers)){
   Class<?> format=Class.forName(P+"render.vertex.type.ChunkModelVertexFormats",true,l);Object compact=format.getField("COMPACT").get(null);
   Object actualFormat=compact.getClass().getMethod("getVertexFormat").invoke(compact);int vertexStride=(int)actualFormat.getClass().getMethod("getStride").invoke(actualFormat);
   check(vertexStride==20,"Pinned upstream compact vertex format changed");int stride=vertices?vertexStride:4;
   Class<?> arena=Class.forName(P+"gl.arena.AsyncBufferArena",true,l),cmd=Class.forName(P+"gl.device.CommandList",true,l),staging=Class.forName(P+"gl.arena.staging.StagingBuffer",true,l),mutable=Class.forName(P+"gl.buffer.GlMutableBuffer",true,l);
   var memory=new GraphicsReference.Commands(mutable);Object commands=java.lang.reflect.Proxy.newProxyInstance(l,new Class<?>[]{cmd},memory);
   int initial=vertices?48384*vertexStride:(48384/4)*6*4;
   Object object=arena.getConstructor(cmd,int.class,staging).newInstance(commands,initial,null);Method alloc=GraphicsReference.method(arena,"alloc",int.class),ensure=arena.getMethod("ensureCapacity",cmd,int.class);Field capacity=GraphicsReference.field(arena,"capacity"),buffer=GraphicsReference.field(arena,"arenaBuffer");
   List<Object> segments=new ArrayList<>();int unaligned=0;int payload=vertices?120000:24000;
   for(int n=0;n<128;n++){
    Object segment=GraphicsReference.invoke(alloc,object,payload);
    if(segment==null){GraphicsReference.invoke(ensure,object,commands,payload);segment=GraphicsReference.invoke(alloc,object,payload);}
    check(segment!=null,"No space after growth");segments.add(segment);
    int offset=(int)segment.getClass().getMethod("getOffset").invoke(segment);if(offset%stride!=0)unaligned++;
    Arrays.fill(memory.stores.get(buffer.get(object)),offset,offset+payload,(byte)(n+1));
    if(n>24&&n%5==0){int index=n-16;Object removed=segments.set(index,null);if(removed!=null)removed.getClass().getMethod("delete").invoke(removed);}
    GraphicsReference.invoke(GraphicsReference.method(arena,"checkAssertions0"),object);
    if(candidate){check(capacity.getInt(object)%stride==0,"Capacity lost original element alignment");for(Object s:segments)if(s!=null){int o=(int)s.getClass().getMethod("getOffset").invoke(s);check(o%stride==0,"Existing geometry moved between vertices");}}
   }
   // RegionChunkRenderer uses integer offset/stride as baseVertex. Reconstruct
   // exactly that byte address and verify it still names each stored mesh.
   int wrongAddresses=0;byte[] store=memory.stores.get(buffer.get(object));
   for(int n=0;n<segments.size();n++)if(segments.get(n)!=null){Object s=segments.get(n);int offset=(int)s.getClass().getMethod("getOffset").invoke(s),drawAddress=(offset/stride)*stride;if(drawAddress!=offset)wrongAddresses++;if(candidate)for(int b=0;b<payload;b++)check(store[drawAddress+b]==(byte)(n+1),"Renderer would read the wrong vertex bytes");}
   if(candidate)check(unaligned==0&&wrongAddresses==0,"Aligned capacity still produced bad draw addresses");
   arena.getMethod("delete",cmd).invoke(object,commands);
   System.out.println("MESH_ALIGNMENT_CASE candidate="+candidate+" role="+(vertices?"vertex":"index")+" stride="+stride+" originalCapacity="+initial+" finalCapacity="+capacity.getInt(object)+" observedUnalignedUploads="+unaligned+" wrongDrawAddresses="+wrongAddresses+" allocations="+memory.allocations+" CPUByteStoreOnly=true");return unaligned+wrongAddresses;
  }
 }
 static void rendererContract(Path sodium)throws Exception{
  try(var jar=new java.util.jar.JarFile(sodium.toFile());InputStream in=jar.getInputStream(jar.getJarEntry(P.replace('.','/')+"render/chunk/RegionChunkRenderer.class"))){
   ClassNode node=new ClassNode(Opcodes.ASM8);new ClassReader(in.readAllBytes()).accept(node,0);int count=0;
   for(MethodNode m:node.methods)for(AbstractInsnNode i:m.instructions)if(i instanceof MethodInsnNode call&&call.name.equals("getStride")&&i.getNext()!=null&&i.getNext().getOpcode()==Opcodes.IDIV)count++;
   check(count==1,"Pinned renderer offset/stride draw contract changed");
  }
 }
 public static void main(String[] args)throws Throwable{
  Path sodium=Path.of(args[0]);rendererContract(sodium);
  try(URLClassLoader previous=new URLClassLoader(new URL[]{Path.of(args[1]).toUri().toURL()},ClassLoader.getPlatformClassLoader())){
   check(replay(sodium,previous,false,true)>0,"Did not reproduce delivered207 vertex-address regression");
   check(replay(sodium,previous,false,false)>0,"Did not reproduce delivered207 index-alignment regression");
  }
  replay(sodium,MeshAlignmentReference.class.getClassLoader(),true,true);replay(sodium,MeshAlignmentReference.class.getClassLoader(),true,false);
  for(int q:new int[]{1,4,20,72576,241920})for(int i=1;i<500;i++){
   int capacity=Math.multiplyExact(q,i),minimum=MeshGrowth.minimum(capacity,capacity,q+1,q,q);check(minimum%q==0&&minimum>capacity,"Required growth unaligned");
   for(long spare:new long[]{0,MeshGrowth.SPARE_BUDGET-1,MeshGrowth.SPARE_BUDGET,MeshGrowth.SPARE_BUDGET+1}){int preferred=MeshGrowth.preferred(capacity,minimum,spare,q);check(preferred>=minimum&&preferred%q==0,"Budget rounding broke alignment");check((long)preferred-minimum<=Math.max(0,MeshGrowth.SPARE_BUDGET-spare),"Padding allowance exceeded");}
  }
  System.out.println("MESH_ALIGNMENT_REFERENCE_PASS delivered207BugReproduced=true realVertexStride=true originalArenaQuantumPreserved=true fragmentedFreesAndCompaction=true rendererAddressedSentinelBytes=true budgetAndFallbackAligned=true physicalPs4=false actualGpu=false");
 }
}
