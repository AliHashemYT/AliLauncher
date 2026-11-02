package org.ps4java.launch;
import java.io.PrintStream;
import java.lang.ref.WeakReference;
import java.lang.reflect.*;
import java.util.*;
import java.util.concurrent.*;
/** Bounded coarse events; no chunk scheduling, returned futures or buffers are changed. */
public final class ChunkPipeline {
 public static volatile long originNs;
 private static final Object LOCK=new Object();
 private static final int MAX_CHUNKS=1024,MAX_QUEUED=4096,WINDOW=2048;
 private static final String[] METRICS={"server_future","client_decode","mesh_queue","mesh_build","upload_queue","upload_body","client_to_first_draw","request_to_first_draw","frame"};
 private static final long[][] times=new long[METRICS.length][WINDOW];private static final long[] counts=new long[METRICS.length];
 private static final LinkedHashMap<Key,Row> chunks=new LinkedHashMap<>();
 private static final IdentityHashMap<Object,Token> queued=new IdentityHashMap<>();
 private static final IdentityHashMap<Object,Upload> uploads=new IdentityHashMap<>();
 private static final Map<Class<?>,Map<String,AccessibleObject>> members=new ConcurrentHashMap<>();
 private static final ThreadLocal<Token> current=new ThreadLocal<>();
 private static long errors,evictions,queueDrops,unattributed,sequence,revision,draws,meshCompletions,uploadCompletions,generated;
 private static volatile boolean playing;private static long frameStart,frameId;private static volatile long publishedFrame;
 private static WeakReference<Object> builder=new WeakReference<>(null);
 private static String route="unobserved";
 private static final class Key {final String dimension;final int x,z;Key(String d,int x,int z){dimension=d;this.x=x;this.z=z;}public int hashCode(){return dimension.hashCode()*31+x*73428767+z;}public boolean equals(Object o){return o instanceof Key&&x==((Key)o).x&&z==((Key)o).z&&dimension.equals(((Key)o).dimension);}}
 private static final class Row {final Key key;long request,serverDone,sent,received,decoded,meshStart,meshEnd,uploadEnd,firstDraw,frame,changed,lastEmitted,meshRevision,drawRevision;int sectionY;boolean fullGenerated;Row(Key k){key=k;}}
 public static final class Token {final int id;final Row row;final long begin,rev;final int y;final Token previous;final boolean full;Token(int i,Row r,long n,long v,int y,Token p,boolean full){id=i;row=r;begin=n;rev=v;this.y=y;previous=p;this.full=full;}}
 private static final class Upload {final Token mesh;final Object buffer;final long enqueued;long started;Upload(Token t,Object b,long n){mesh=t;buffer=b;enqueued=n;}}
 private static final class Point {final Key key;final int y;Point(Key k,int y){key=k;this.y=y;}}
 private static AccessibleObject member(Class<?> c,String name,boolean method)throws ReflectiveOperationException {
  Map<String,AccessibleObject> map=members.computeIfAbsent(c,x->new ConcurrentHashMap<>());String key=(method?"m":"f")+name;AccessibleObject v=map.get(key);if(v!=null)return v;
  for(Class<?> k=c;k!=null;k=k.getSuperclass())try{v=method?k.getDeclaredMethod(name):k.getDeclaredField(name);v.setAccessible(true);map.put(key,v);return v;}catch(NoSuchMethodException|NoSuchFieldException absent){}
  throw new NoSuchFieldException(c.getName()+"."+name);
 }
 private static Object field(Object o,String n)throws ReflectiveOperationException{return ((Field)member(o.getClass(),n,false)).get(o);}
 private static Object call(Object o,String n)throws ReflectiveOperationException{return ((Method)member(o.getClass(),n,true)).invoke(o);}
 private static int number(Object o,String n)throws ReflectiveOperationException{return ((Number)call(o,n)).intValue();}
 private static String dimension(Object o)throws ReflectiveOperationException {
  if(o==null)return null;Class<?> world=Class.forName("cmm",false,o.getClass().getClassLoader());
  if(world.isInstance(o))return String.valueOf(call(o,"ac"));
  for(Class<?> c=o.getClass();c!=null;c=c.getSuperclass())for(Field f:c.getDeclaredFields())if(!Modifier.isStatic(f.getModifiers())&&world.isAssignableFrom(f.getType())){f.setAccessible(true);Object value=f.get(o);if(value!=null)return String.valueOf(call(value,"ac"));}
  return null;
 }
 private static Point point(Object receiver,Object detail,Object world,int id)throws ReflectiveOperationException {
  Object position=detail;String dim=null;int y=Integer.MIN_VALUE;
  if(id==20||id==21||id==26){Object task=id==26?detail:receiver;if(task==null||!task.getClass().getName().equals("fmp$c$b"))return null;Object section=field(task,"f"),b=field(section,"d");dim=dimension(field(b,"o"));builder=new WeakReference<>(b);position=call(section,"f");int x=number(position,"u"),z=number(position,"w");y=number(position,"v")>>4;return dim==null?null:new Point(new Key(dim,x>>4,z>>4),y);}
  dim=dimension(world!=null?world:receiver);
  if(position instanceof List<?>){List<?> list=(List<?>)position;if(list.isEmpty())return null;position=list.get(list.size()/2);}
  if(position==null||dim==null)return null;
  if(position instanceof Long){long p=(Long)position;return new Point(new Key(dim,(int)(p>>32),(int)p),y);}
  String name=position.getClass().getName();
  if(!name.equals("clt")){Class<?> chunk=Class.forName("ddx",false,position.getClass().getClassLoader());if(chunk.isInstance(position))position=call(position,"f");else if(name.equals("ahp"))position=call(position,"j");else return null;}
  return new Point(new Key(dim,((Number)field(position,"e")).intValue(),((Number)field(position,"f")).intValue()),y);
 }
 public static Object position(int x,int z){return Long.valueOf(((long)x<<32)|(z&0xffffffffL));}
 private static Row row(Key k){Row r=chunks.get(k);if(r==null){if(chunks.size()>=MAX_CHUNKS){Iterator<Key>i=chunks.keySet().iterator();i.next();i.remove();evictions++;}r=new Row(k);chunks.put(k,r);}r.changed=++sequence;return r;}
 private static void time(int id,long ns){if(ns>=0){long n=counts[id]++;times[id][(int)(n%WINDOW)]=ns;}}
 public static Object enter(int id,Object receiver,Object detail,Object world){
  try {
   long now=System.nanoTime();
   if(id==28){Token t=current.get();return t==null?null:new Token(28,t.row,now,t.rev,t.y,null,false);} // Drawing's getter path has no reflection/allocation.
   if(id==22){synchronized(LOCK){Upload u=uploads.remove(detail);if(u!=null){u.started=now;time(4,now-u.enqueued);return u;}}return null;}
   if(!(id==13||id==14||id==15||id==18||id==19||id==20||id==21||id==23||id==24||id==25||id==26||id==31))return null;
   Point p=point(receiver,detail,world,id);if(p==null){synchronized(LOCK){unattributed++;}return null;}
   if(((p.key.x*31+p.key.z)&3)!=0)return null;
   synchronized(LOCK){Row r=row(p.key);Token prior=current.get();long rev=id==21&&prior!=null&&prior.row==r?prior.rev:++revision;Token t=new Token(id,r,now,rev,p.y,prior,id==19&&String.valueOf(receiver).endsWith("full"));
    if(id==23&&r.request==0)r.request=now;
    if(id==24)r.sent=now;
    if(id==25){r.received=now;r.decoded=0;r.firstDraw=0;}
    if(id==31){chunks.remove(p.key);return null;}
    if(id==26){if(queued.size()<MAX_QUEUED)queued.put(detail,t);else queueDrops++;}
    if(id==20){Token q=queued.remove(receiver);if(q!=null)time(2,now-q.begin);r.meshStart=now;r.sectionY=p.y;r.meshRevision=rev;current.set(t);}
    if(id==21){r.meshStart=now;r.sectionY=p.y;r.meshRevision=rev;current.set(t);}
    return t;
   }
  }catch(Throwable observerFailure){synchronized(LOCK){errors++;}return null;}
 }
 public static void exit(Object marker,Object result,Throwable failure){
  if(marker==null)return;
  try {
   long now=System.nanoTime();
   if(marker instanceof Upload){Upload u=(Upload)marker;synchronized(LOCK){time(5,now-u.started);if(failure==null){u.mesh.row.uploadEnd=now;u.mesh.row.changed=++sequence;uploadCompletions++;((ChunkTraceBuffer)u.buffer).orbiscraft$pending(u);}}return;}
   if(!(marker instanceof Token))return;Token t=(Token)marker;
   if(t.id==20||t.id==21)current.set(t.previous);
   synchronized(LOCK){
    Row r=t.row;r.changed=++sequence;
    if(t.id==28){if(failure==null&&result instanceof ChunkTraceBuffer)((ChunkTraceBuffer)result).orbiscraft$source(t);return;}
    if(t.id==21){time(3,now-t.begin);if(failure==null){r.meshEnd=now;meshCompletions++;}}
    if(t.id==25){time(1,now-t.begin);if(failure==null)r.decoded=now;}
    if(t.id==23&&failure==null&&result instanceof CompletableFuture<?>){((CompletableFuture<?>)result).whenComplete((value,error)->{synchronized(LOCK){if(error==null){r.serverDone=System.nanoTime();time(0,r.serverDone-t.begin);}else errors++;}});}
    if(t.full&&failure==null&&result instanceof CompletableFuture<?>){((CompletableFuture<?>)result).whenComplete((value,error)->{if(error==null)synchronized(LOCK){if(!r.fullGenerated){r.fullGenerated=true;generated++;}}});}
   }
  }catch(Throwable observerFailure){synchronized(LOCK){errors++;}}
 }
 public static void scheduleUpload(Object rendered,Object buffer){
  try {if(!(buffer instanceof ChunkTraceBuffer))return;Object source=((ChunkTraceBuffer)buffer).orbiscraft$source();if(!(source instanceof Token))return;
   synchronized(LOCK){if(uploads.size()>=MAX_QUEUED){queueDrops++;return;}uploads.put(rendered,new Upload((Token)source,buffer,System.nanoTime()));}
  }catch(Throwable e){synchronized(LOCK){errors++;}}
 }
 public static void draw(Object value){if(!(value instanceof Upload))return;Upload u=(Upload)value;long now=System.nanoTime();synchronized(LOCK){Row r=u.mesh.row;if(r.firstDraw==0&&r.decoded>0&&u.mesh.begin>=r.decoded){r.firstDraw=now;r.frame=frameId;r.drawRevision=u.mesh.rev;time(6,now-r.decoded);if(r.request>0&&r.received>=r.request&&r.received-r.request<60_000_000_000L)time(7,now-r.request);r.changed=++sequence;}draws++;}}
 public static void phase(String phase){playing=phase.equals("world");if(phase.equals("title")){synchronized(LOCK){queued.clear();uploads.clear();chunks.clear();}}}
 public static void frameStart(){frameStart=System.nanoTime();frameId++;}
 public static void frameStop(){if(playing&&frameStart!=0){synchronized(LOCK){time(8,System.nanoTime()-frameStart);}}publishedFrame=frameId;}
 public static void route(Object player){try{if(player!=null)route="{\"x\":"+call(player,"dn")+",\"y\":"+call(player,"dp")+",\"z\":"+call(player,"dt")+"}";}catch(Throwable e){route="unavailable";}}
 private static String quote(String s){return "\""+s.replace("\\","\\\\").replace("\"","\\\"")+"\"";}
 public static void report(PrintStream out,long elapsedMs){
  List<String> lines=new ArrayList<>();long[][] windows=new long[METRICS.length][];long[] totals;
  synchronized(LOCK){totals=counts.clone();for(int i=0;i<METRICS.length;i++)windows[i]=Arrays.copyOf(times[i],(int)Math.min(counts[i],WINDOW));
   int emitted=0;for(Row r:chunks.values())if(r.changed!=r.lastEmitted&&emitted++<24){r.lastEmitted=r.changed;lines.add("CHUNK_TIMELINE {\"elapsedMs\":"+elapsedMs+",\"dimension\":"+quote(r.key.dimension)+",\"x\":"+r.key.x+",\"z\":"+r.key.z+",\"sectionY\":"+r.sectionY+",\"requestNs\":"+r.request+",\"serverDoneNs\":"+r.serverDone+",\"serverSendNs\":"+r.sent+",\"clientReceivedNs\":"+r.received+",\"clientDecodedNs\":"+r.decoded+",\"meshStartNs\":"+r.meshStart+",\"meshEndNs\":"+r.meshEnd+",\"uploadEndNs\":"+r.uploadEnd+",\"firstNonzeroDrawNs\":"+r.firstDraw+",\"meshRevision\":"+r.meshRevision+",\"firstDrawRevision\":"+r.drawRevision+",\"frameId\":"+r.frame+",\"pixelVisibilityProven\":false}");}
   lines.add("CHUNK_STREAM_META {\"elapsedMs\":"+elapsedMs+",\"sampleColumnDivisor\":4,\"trackedColumns\":"+chunks.size()+",\"observedQueuedTasks\":"+queued.size()+",\"observedQueuedUploads\":"+uploads.size()+",\"meshCompletions\":"+meshCompletions+",\"uploadCompletions\":"+uploadCompletions+",\"sampledUniqueFullGenerationFutures\":"+generated+",\"firstDraws\":"+draws+",\"evictions\":"+evictions+",\"observerDrops\":"+queueDrops+",\"observerErrors\":"+errors+",\"unattributedEvents\":"+unattributed+",\"frameId\":"+publishedFrame+",\"route\":"+quote(route)+",\"scope\":\"sampled_columns;_queues_are_trace_observations_not_scheduler_queues;_first_draw_is_not_pixel_or_HDMI_visibility;_no_scheduler_or_future_modification\"}");
  }
  for(int i=0;i<windows.length;i++){long[] a=windows[i];if(a.length==0)continue;Arrays.sort(a);long sum=0;for(long n:a)sum+=n;long lowSum=0;int lows=Math.max(1,(a.length+99)/100);for(int k=a.length-lows;k<a.length;k++)lowSum+=a[k];lines.add("CHUNK_STREAM_LATENCY {\"elapsedMs\":"+elapsedMs+",\"stage\":"+quote(METRICS[i])+",\"totalObservations\":"+totals[i]+",\"rollingWindow\":"+a.length+",\"p50Ns\":"+a[(a.length-1)/2]+",\"p95Ns\":"+a[(int)Math.ceil(a.length*.95)-1]+",\"p99Ns\":"+a[(int)Math.ceil(a.length*.99)-1]+",\"maximumNs\":"+a[a.length-1]+",\"averageNs\":"+(sum/a.length)+",\"averageFps\":"+(i==8&&sum>0?a.length*1e9/sum:0)+",\"onePercentLowFps\":"+(i==8&&lowSum>0?lows*1e9/lowSum:0)+"}");}
  Object b=builder.get();if(b!=null)try{lines.add("CHUNK_QUEUE_SNAPSHOT {\"elapsedMs\":"+elapsedMs+",\"meshTasks\":"+number(b,"b")+",\"uploads\":"+number(b,"c")+",\"availableBuilders\":"+number(b,"d")+"}");}catch(Throwable e){synchronized(LOCK){errors++;}}
  for(String line:lines)out.println(line);
 }
}
