package org.ps4java.launch;
import java.io.*;
import java.lang.ref.WeakReference;
import java.nio.file.*;
import java.util.*;
/** Worker-owned L1 above vanilla's 100-position cache; invalidated at vanilla's exact clear boundary. */
public final class MeshLightCache {
 public static volatile boolean enabled=true;
 private static final int N=32768;
 private final long[] keys=new long[N];
 private final int[] stamps=new int[N],light=new int[N],ao=new int[N];
 private final byte[] valid=new byte[N];
 private int generation=1;
 private long lightHits,lightMisses,aoHits,aoMisses,clears,collisions;
 private volatile long publishedLightHits,publishedLightMisses,publishedAoHits,publishedAoMisses,publishedClears,publishedCollisions;
 private static final List<WeakReference<MeshLightCache>> REGISTRY=new ArrayList<>();
 private static long registryDropped;
 public MeshLightCache(){synchronized(REGISTRY){REGISTRY.removeIf(x->x.get()==null);if(REGISTRY.size()<32)REGISTRY.add(new WeakReference<>(this));else registryDropped++;}}
 public static MeshLightCache create(){try{return new MeshLightCache();}catch(OutOfMemoryError failure){enabled=false;System.out.println("MESH_CACHE_MODE allocation_failed_using_original_vanilla");return null;}}
 public static void clear(MeshLightCache cache){if(cache!=null)cache.clear();}
 private static String notice,warning;
 public static void configure(){
  String value=System.getProperty("ps4java.mesh.cache.mode","tile");
  String config=System.getProperty("ps4java.mesh.mode.file","");
  if(!config.isEmpty())try{byte[] data;try(InputStream stream=Files.newInputStream(Path.of(config))){data=stream.readNBytes(129);}if(data.length>128)throw new IOException("mesh mode file too large");Properties p=new Properties();p.load(new ByteArrayInputStream(data));value=p.getProperty("mode",value).trim();}catch(NoSuchFileException absent){}catch(IOException e){value="vanilla";warning="MESH_CACHE_MODE config_read_failed_using_vanilla "+e.getClass().getSimpleName();}
  if(!value.equals("tile")&&!value.equals("vanilla"))throw new IllegalArgumentException("Unknown mesh cache mode");
  enabled=value.equals("tile");notice="MESH_CACHE_MODE {\"mode\":\""+value+"\",\"capacityPerWorker\":32768,\"estimatedPrimitiveBytesPerWorker\":688128,\"vanillaClearBoundaryRetained\":true,\"renderDistanceChanged\":false}";
 }
 public static void announce(){if(warning!=null)System.out.println(warning);if(notice!=null)System.out.println(notice);}
 // Minecraft's packed BlockPos: X[38..63], Z[12..37], Y[0..11]. Full key check handles all aliases.
 private static int index(long key){return (int)(key&31L)|((int)(key>>>12)&31)<<5|((int)(key>>>38)&31)<<10;}
 public int light(long key){int i=index(key);if(stamps[i]==generation&&keys[i]==key&&(valid[i]&1)!=0){lightHits++;return light[i];}lightMisses++;return Integer.MAX_VALUE;}
 public float ao(long key){int i=index(key);if(stamps[i]==generation&&keys[i]==key&&(valid[i]&2)!=0){aoHits++;return Float.intBitsToFloat(ao[i]);}aoMisses++;return Float.NaN;}
 private int prepare(long key){int i=index(key);if(stamps[i]!=generation||keys[i]!=key){if(stamps[i]==generation&&keys[i]!=key)collisions++;keys[i]=key;stamps[i]=generation;valid[i]=0;}return i;}
 public void light(long key,int value){int i=prepare(key);light[i]=value;valid[i]|=1;}
 public void ao(long key,float value){int i=prepare(key);ao[i]=Float.floatToRawIntBits(value);valid[i]|=2;}
 public void clear(){
  if(++generation==0){Arrays.fill(stamps,0);generation=1;}
  clears++;publishedLightHits=lightHits;publishedLightMisses=lightMisses;publishedAoHits=aoHits;publishedAoMisses=aoMisses;publishedClears=clears;publishedCollisions=collisions;
 }
 public static void report(PrintStream out){long lh=0,lm=0,ah=0,am=0,c=0,alias=0;int workers=0;long dropped;
  synchronized(REGISTRY){dropped=registryDropped;for(WeakReference<MeshLightCache>w:REGISTRY){MeshLightCache x=w.get();if(x!=null){workers++;lh+=x.publishedLightHits;lm+=x.publishedLightMisses;ah+=x.publishedAoHits;am+=x.publishedAoMisses;c+=x.publishedClears;alias+=x.publishedCollisions;}}}
  out.println("MESH_CACHE_METRIC {\"mode\":\""+(enabled?"tile":"vanilla")+"\",\"workers\":"+workers+",\"lightHits\":"+lh+",\"lightMisses\":"+lm+",\"aoHits\":"+ah+",\"aoMisses\":"+am+",\"clearBoundaries\":"+c+",\"safeKeyCollisions\":"+alias+",\"registryDropped\":"+dropped+",\"scope\":\"completed_mesh_boundaries;_misses_execute_original_vanilla_method;_no_new_light_formula\"}");
 }
}
