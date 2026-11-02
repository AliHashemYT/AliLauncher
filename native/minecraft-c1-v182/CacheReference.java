package org.ps4java.game;
import com.mojang.serialization.*;
import com.mojang.datafixers.util.Pair;
import com.google.gson.*;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.util.concurrent.*;

/** PC-only reference against the original game's real registries, codec and saved palette entries. */
public final class CacheReference {
 static Class<?> compound,tag;static Method putString,putTag;static DynamicOps<Object> ops;
 static Object input(JsonObject value)throws Exception {
  Object n=compound.getConstructor().newInstance();putString.invoke(n,"Name",value.get("Name").getAsString());
  if(value.has("Properties")){Object p=compound.getConstructor().newInstance();for(var e:value.getAsJsonObject("Properties").entrySet())putString.invoke(p,e.getKey(),e.getValue().getAsString());putTag.invoke(n,"Properties",p);}return n;
 }
 static void require(boolean ok,String why){if(!ok)throw new AssertionError(why);}
 static void equal(DataResult<Pair<Object,Object>> a,DataResult<Pair<Object,Object>> b,Object in){
  require(a.lifecycle().equals(b.lifecycle()),"lifecycle");require(a.error().map(x->x.message()).equals(b.error().map(x->x.message())),"error");
  require(a.result().isPresent()==b.result().isPresent(),"success/partial");
  if(a.result().isPresent()){require(a.result().get().getFirst()==b.result().get().getFirst(),"canonical state identity");require(b.result().get().getSecond()==in,"input remainder identity");}
 }
 static volatile long blackhole;
 static long bench(Codec<Object> codec,List<Object> inputs,int rounds){long t=System.nanoTime(),sum=0;for(int i=0;i<rounds;i++)for(Object n:inputs)sum+=System.identityHashCode(codec.decode(ops,n).result().orElseThrow().getFirst());blackhole=sum;return System.nanoTime()-t;}
 @SuppressWarnings("unchecked") public static void run(String file)throws Exception {
  Class.forName("aa").getMethod("a").invoke(null);Class.forName("acs").getMethod("a").invoke(null);
  compound=Class.forName("qr");tag=Class.forName("rk");putString=compound.getMethod("a",String.class,String.class);putTag=compound.getMethod("a",String.class,tag);ops=(DynamicOps<Object>)Class.forName("rc").getField("a").get(null);
  Codec<Object> cached=(Codec<Object>)Class.forName("dcb").getField("b").get(null),original=(Codec<Object>)PaletteCodecCache.originalForReference();require(original!=null&&cached instanceof PaletteCodecCache,"actual static codec assignment");
  List<Object> inputs=new ArrayList<>();for(JsonElement e:JsonParser.parseString(Files.readString(Path.of(file))).getAsJsonArray())inputs.add(input(e.getAsJsonObject()));require(inputs.size()>100,"real saved palettes");
  for(Object n:inputs){equal(original.decode(ops,n),cached.decode(ops,n),n);equal(original.decode(ops,n),cached.decode(ops,n),n);Object state=original.decode(ops,n).result().orElseThrow().getFirst();require(original.encodeStart(ops,state).equals(cached.encodeStart(ops,state)),"encode delegation");}
  Object mutate=input(JsonParser.parseString("{\"Name\":\"minecraft:stone\"}").getAsJsonObject());cached.decode(ops,mutate);putString.invoke(mutate,"Name","minecraft:dirt");equal(original.decode(ops,mutate),cached.decode(ops,mutate),mutate);
  for(String bad:new String[]{"{}","{\"Name\":\"minecraft:no_such_block\"}","{\"Name\":\"minecraft:oak_log\",\"Properties\":{\"axis\":\"invalid\"}}"}){JsonObject j=JsonParser.parseString(bad).getAsJsonObject();Object n=j.has("Name")?input(j):compound.getConstructor().newInstance();equal(original.decode(ops,n),cached.decode(ops,n),n);equal(original.decode(ops,n),cached.decode(ops,n),n);}
  Object list=ops.createList(inputs.subList(0,100).stream());var a=original.listOf().decode(ops,list);var b=cached.listOf().decode(ops,list);require(a.equals(b),"palette list codec");
  ExecutorService pool=Executors.newFixedThreadPool(4);List<Future<?>> work=new ArrayList<>();for(int k=0;k<4;k++)work.add(pool.submit(()->{for(int i=0;i<10;i++)for(Object n:inputs)equal(original.decode(ops,n),cached.decode(ops,n),n);}));for(Future<?> f:work)f.get();pool.shutdown();
  bench(original,inputs,2);bench(cached,inputs,2);List<Long> baseline=new ArrayList<>(),optimized=new ArrayList<>();for(int i=0;i<5;i++){if((i&1)==0){baseline.add(bench(original,inputs,10));optimized.add(bench(cached,inputs,10));}else{optimized.add(bench(cached,inputs,10));baseline.add(bench(original,inputs,10));}}
  System.out.println("PALETTE_BENCH "+new Gson().toJson(Map.of("entriesPerRound",inputs.size(),"roundsPerSample",10,"originalNs",baseline,"cachedNs",optimized,"metrics",PaletteCodecCache.snapshot())));
  Codec<Object> partial=new Codec<>(){public<T>DataResult<Pair<Object,T>> decode(DynamicOps<T> o,T n){return DataResult.error(()->"partial",Pair.of(this,n));}public<T>DataResult<T>encode(Object v,DynamicOps<T>o,T p){return DataResult.error(()->"encode");}};Codec<Object> guarded=PaletteCodecCache.wrap(partial);Object n=inputs.get(0);require(guarded.decode(ops,n).error().orElseThrow().message().equals("partial"),"partial retained");require(guarded.decode(ops,n).error().isPresent(),"partial not cached");
  Codec<Object> bounded=PaletteCodecCache.wrap(original);for(int i=0;i<2200;i++){Object q=compound.getMethod("h").invoke(n);putString.invoke(q,"ignored-reference-tag",String.valueOf(i));bounded.decode(ops,q);}String s=PaletteCodecCache.snapshot();require(s.contains("\"entries\":2048"),"hard capacity "+s);
  System.out.println("CACHE_REFERENCE_PASS original_codec_errors_lifecycle_remainders_mutation_encoding_list_concurrency_capacity");
 }
}
