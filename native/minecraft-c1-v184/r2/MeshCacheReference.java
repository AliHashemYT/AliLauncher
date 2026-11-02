package org.ps4java.launch;
import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.jar.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;
/** Executes original and patched vanilla cache bodies with controlled light/world providers. */
public final class MeshCacheReference {
 static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);}
 static final class Isolated extends ClassLoader {
  final JarFile jar;final boolean patched;
  Isolated(Path game,boolean patch)throws IOException{super(MeshCacheReference.class.getClassLoader());jar=new JarFile(game.toFile());patched=patch;}
  @Override protected Class<?> loadClass(String n,boolean resolve)throws ClassNotFoundException {
   if(!n.startsWith("fkq$d"))return super.loadClass(n,resolve);
   synchronized(getClassLoadingLock(n)){Class<?> c=findLoadedClass(n);if(c==null)try{
    byte[] b;try(InputStream in=jar.getInputStream(jar.getJarEntry(n+".class"))){b=in.readAllBytes();}
    if(patched&&n.equals("fkq$d"))b=MeshPatches.patch(b);
    // Test isolation only: do not require the rest of Minecraft as a nest host.
    ClassNode node=new ClassNode(Opcodes.ASM8);new ClassReader(b).accept(node,0);node.nestHostClass=null;node.nestMembers=null;ClassWriter writer=new ClassWriter(0);node.accept(writer);b=writer.toByteArray();
    c=defineClass(n,b,0,b.length);
   }catch(IOException e){throw new ClassNotFoundException(n,e);}if(resolve)resolveClass(c);return c;}
  }
 }
 static long pack(int x,int y,int z){return ((long)x&0x3ffffffL)<<38|((long)z&0x3ffffffL)<<12|((long)y&4095L);}
 static Map<String,Long> run(Path game,boolean patch,boolean enabled)throws Exception{
  MeshLightCache.enabled=enabled;Isolated loader=new Isolated(game,patch);Class<?> c=Class.forName("fkq$d",true,loader);Constructor<?> ctor=c.getDeclaredConstructor();ctor.setAccessible(true);Object cache=ctor.newInstance();
  Class<?> state=Class.forName("dcb"),world=Class.forName("clp"),pos=Class.forName("gu"),provider=Class.forName("fjv");
  Object s=state.getConstructor().newInstance(),w=Class.forName("LightWorld").getConstructor().newInstance();Constructor<?> position=pos.getConstructor(long.class);
  Method begin=c.getDeclaredMethod("a"),end=c.getDeclaredMethod("b"),light=c.getDeclaredMethod("a",state,world,pos),ao=c.getDeclaredMethod("b",state,world,pos);for(Method m:List.of(begin,end,light,ao))m.setAccessible(true);
  provider.getField("lightCalls").setLong(null,0);provider.getField("aoCalls").setLong(null,0);long checksum=0,start=System.nanoTime(),queries=0;
  for(int epoch=0;epoch<4;epoch++){provider.getField("epoch").setInt(null,epoch);begin.invoke(cache);
   for(int pass=0;pass<2;pass++)for(int y=-1;y<=16;y++)for(int z=-1;z<=16;z++)for(int x=-1;x<=16;x++){
    long key=pack(x+epoch*32-64,y-64,z-32);Object p=position.newInstance(key);int expected=((Number)provider.getMethod("expectedLight",long.class).invoke(null,key)).intValue();float expectedAo=((Number)provider.getMethod("expectedAo",long.class).invoke(null,key)).floatValue();
    int a=((Number)light.invoke(cache,s,w,p)).intValue();float f=((Number)ao.invoke(cache,s,w,p)).floatValue();check(a==expected&&Float.floatToRawIntBits(f)==Float.floatToRawIntBits(expectedAo),"bit exact cache result across negative coordinates/boundaries");checksum+=a+Float.floatToRawIntBits(f);queries++;
   }end.invoke(cache);
   // With vanilla caching disabled, changed world lighting must be observed immediately.
   Object p=position.newInstance(pack(-32,-64,32));provider.getField("epoch").setInt(null,epoch+31);int a=((Number)light.invoke(cache,s,w,p)).intValue();check(a==((Number)provider.getMethod("expectedLight",long.class).invoke(null,pack(-32,-64,32))).intValue(),"disabled cache uses original current light");
  }
  long ns=System.nanoTime()-start;Map<String,Long> result=new LinkedHashMap<>();result.put("queries",queries);result.put("lightComputations",provider.getField("lightCalls").getLong(null));result.put("aoComputations",provider.getField("aoCalls").getLong(null));result.put("checksum",checksum);result.put("wallNsIncludesReflectionFixture",ns);return result;
 }
 public static void main(String[] args)throws Exception{
  Path game=Path.of(args[0]);Map<String,Long> baseline=run(game,false,false),disabled=run(game,true,false),tile=run(game,true,true);
  check(baseline.get("checksum").equals(tile.get("checksum"))&&baseline.get("checksum").equals(disabled.get("checksum")),"original/disabled/optimized checksums match");
  check(baseline.get("lightComputations").equals(disabled.get("lightComputations")),"disabled path retains original work");
  check(tile.get("lightComputations")<baseline.get("lightComputations")&&tile.get("aoComputations")<baseline.get("aoComputations"),"real original provider work reduced");
  MeshLightCache cache=new MeshLightCache();long k=pack(-1,-64,-1),alias=pack(31,-64,-1);cache.light(k,37);cache.ao(k,-0.0f);check(cache.light(k)==37&&Float.floatToRawIntBits(cache.ao(k))==Float.floatToRawIntBits(-0.0f),"raw float bits retained");cache.light(alias,99);check(cache.light(k)==Integer.MAX_VALUE,"full-key alias is a miss");cache.clear();check(cache.light(alias)==Integer.MAX_VALUE&&Float.isNaN(cache.ao(k)),"clear prevents stale lighting");
  List<Thread> threads=new ArrayList<>();List<Throwable> failures=Collections.synchronizedList(new ArrayList<>());for(int t=0;t<4;t++){final int id=t;Thread th=new Thread(()->{try{MeshLightCache m=new MeshLightCache();for(int n=0;n<100000;n++){long key=pack(n&15,id*16,(n>>4)&15);m.light(key,n);check(m.light(key)==n,"worker isolation");if((n&4095)==0)m.clear();}}catch(Throwable e){failures.add(e);}});threads.add(th);th.start();}for(Thread t:threads)t.join();check(failures.isEmpty(),"parallel worker cache isolation");
  System.out.println("MESH_CACHE_REFERENCE_PASS baseline="+baseline+" disabled="+disabled+" tile="+tile+" collision_clear_parallel_checks=true physicalPs4PerformanceProven=false");MeshLightCache.report(System.out);
 }
}
