package org.ps4java.launch;
import java.nio.file.*;
import java.lang.reflect.*;

/** The actual final growth/rollback code with a failed speculative allocation. */
public final class GrowthFallbackReference {
 public static void main(String[] args)throws Throwable {
  try(var loader=new GraphicsReference.SodiumLoader(Path.of(args[0]))){
   String prefix="me.jellysquid.mods.sodium.client.";
   Class<?> type=Class.forName(prefix+"gl.arena.AsyncBufferArena",true,loader),cmd=Class.forName(prefix+"gl.device.CommandList",true,loader),staging=Class.forName(prefix+"gl.arena.staging.StagingBuffer",true,loader),mutable=Class.forName(prefix+"gl.buffer.GlMutableBuffer",true,loader);
   var memory=new GraphicsReference.Commands(mutable);boolean[] fail={false};int[] failures={0};
   Object commands=Proxy.newProxyInstance(loader,new Class<?>[]{cmd},(proxy,m,a)->{
    if(m.getName().equals("allocateStorage")&&fail[0]){fail[0]=false;failures[0]++;throw new IllegalStateException("Orbis GPU buffer allocation failed: injected spare-only refusal");}
    return memory.invoke(proxy,m,a);
   });
   Object arena=type.getConstructor(cmd,int.class,staging).newInstance(commands,4096,null);fail[0]=true;
   GraphicsReference.invoke(type.getMethod("ensureCapacity",cmd,int.class),arena,commands,8192);
   GraphicsReference.check(failures[0]==1&&GraphicsReference.field(type,"capacity").getInt(arena)==8192,"Speculative allocation did not fall back to fitting minimum");
   GraphicsReference.check(memory.stores.size()==1,"Fallback retained failed or old storage");
   GraphicsReference.invoke(GraphicsReference.method(type,"checkAssertions0"),arena);
   System.out.println("MESH_GROWTH_FALLBACK_PASS actualPinnedConstructor=true actualFinalGrowth=true preferredAllocationFailureRestoresOld=true exactMinimumRetry=true noExtraStoreLeak=true actualGpu=false physicalPs4=false");
  }
 }
}
