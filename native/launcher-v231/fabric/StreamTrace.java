package org.ps4java.launch;
import java.lang.reflect.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicLong;
import java.io.PrintStream;

/** Bounded, coarse coordinate correlation. No network, file I/O, waits or world mutation. */
public final class StreamTrace {
 public record Pos(int x,int y,int z){}
 private interface Locate {Pos at(Object o)throws Exception;}
 private static final Locate NONE=o->null;
 private static final AtomicLong errors=new AtomicLong();
 private static final ClassValue<Locate> locate=new ClassValue<>(){
  protected Locate computeValue(Class<?> type){try{
   if(type==Pos.class)return o->(Pos)o;
   for(Class<?> c=type;c!=null;c=c.getSuperclass()){
    String name=FabricNames.officialName(c.getName());
    if(name.equals("gu")){Method x=FabricNames.getMethod(type,"u"),y=FabricNames.getMethod(type,"v"),z=FabricNames.getMethod(type,"w");return o->new Pos(((Number)x.invoke(o)).intValue()>>4,((Number)y.invoke(o)).intValue()>>4,((Number)z.invoke(o)).intValue()>>4);}
    if(name.equals("clt")){Field x=FabricNames.getField(type,"e"),z=FabricNames.getField(type,"f");return o->new Pos(x.getInt(o),Integer.MIN_VALUE,z.getInt(o));}
   }
   if(type.getName().equals("me.jellysquid.mods.sodium.client.render.chunk.RenderSection")){
    Method x=type.getMethod("getChunkX"),y=type.getMethod("getChunkY"),z=type.getMethod("getChunkZ");return o->new Pos(((Number)x.invoke(o)).intValue(),((Number)y.invoke(o)).intValue(),((Number)z.invoke(o)).intValue());
   }
   for(Field f:type.getDeclaredFields())if(FabricNames.officialName(f.getType().getName()).equals("fmp$c")){f.setAccessible(true);return o->position(f.get(o));}
   for(Field f:type.getDeclaredFields())if(f.getName().equals("render")&&f.getType().getName().endsWith(".RenderSection")){f.setAccessible(true);return o->position(f.get(o));}
   // Actual chunk/getPos, hit/getBlockPos or render-section/getOrigin contract;
   // select by return type rather than guessing inherited obfuscated overloads.
   for(Method m:type.getMethods())if(m.getParameterCount()==0&&Set.of("gu","clt").contains(FabricNames.officialName(m.getReturnType().getName())))return o->position(m.invoke(o));
  }catch(Throwable unavailable){errors.incrementAndGet();}return NONE;}
 };
 private static Pos position(Object o){try{return o==null?null:locate.get(o.getClass()).at(o);}catch(Throwable failure){errors.incrementAndGet();return null;}}
 public static Object column(int x,int z){return new Pos(x,Integer.MIN_VALUE,z);}
 public static Object section(int x,int y,int z){return new Pos(x,y,z);}
 private static final Object lock=new Object(),frameLock=new Object();
 private static final int LIMIT=512,ACTIONS=64;
 private static final LinkedHashMap<Long,Column> chunks=new LinkedHashMap<>();
 private static final ArrayDeque<Action> actions=new ArrayDeque<>();
 private static final ArrayDeque<Column> activated=new ArrayDeque<>();
 private static volatile boolean pendingFrames;
 private static long origin,epoch,nextAction,evictions,lastActionNs;
 private static volatile String phase="startup";
 private static volatile boolean configured;
 private static long previousFrame,frameBegin;
 private static final long[] frameIntervals=new long[8192];private static int frameCount;private static long frameDropped;
 private static long frameWorst;
 private static final class Column {final Pos pos;final long[] first=new long[36],last=new long[36];long activated,frame;boolean emitted,queued;Column(Pos p){pos=p;}}
 private static final class Action {long id,start,end,serverEnd,meshStart,meshEnd,upload,frame,worstFrame;final Pos pos;final int kind;boolean successful,emitted;Action(Pos p,int k){pos=p;kind=k;}}
 private record Token(int id,Pos pos,Column column,Action action,boolean vanillaTask){}
 public static void configure(long originNs){origin=originNs;configured=true;}
 public static void phase(String value){phase=value;if(!configured)return;synchronized(lock){if(value.equals("world-loading")){epoch++;chunks.clear();actions.clear();activated.clear();pendingFrames=false;}}synchronized(frameLock){previousFrame=0;frameCount=0;frameWorst=0;frameDropped=0;}}
 private static long key(Pos p){return ((long)p.x<<32)^(p.z&0xffffffffL);}
 private static boolean matches(Pos a,Pos b){return a.x==b.x&&a.z==b.z&&(a.y==Integer.MIN_VALUE||b.y==Integer.MIN_VALUE||a.y==b.y);}
 public static Object begin(int id,Object receiver,Object detail,long now){
  if(!configured)return null;
  Pos pos=position(detail);if(pos==null&&(id==20||id==21||id==27||id==35))pos=position(receiver);if(pos==null)return null;
  synchronized(lock){
   Column c=chunks.get(key(pos));if(c==null){if(chunks.size()==LIMIT){chunks.remove(chunks.keySet().iterator().next());evictions++;}c=new Column(pos);chunks.put(key(pos),c);}
   Action a=null;
   if(id==23||id==25){a=new Action(pos,id);a.id=++nextAction;a.start=now;lastActionNs=now;if(actions.size()==ACTIONS)actions.removeFirst();actions.addLast(a);}
   else for(Iterator<Action> i=actions.descendingIterator();i.hasNext();){Action n=i.next();if(now-n.start>5_000_000_000L)break;if(n.frame==0&&matches(n.pos,pos)){a=n;break;}}
   if(c.first[id]==0)c.first[id]=now;
   if(id==21&&a!=null&&a.meshStart==0)a.meshStart=now;
   return new Token(id,pos,c,a,id==20&&receiver!=null&&FabricNames.officialName(receiver.getClass().getName()).equals("fmp$c$b"));
  }
 }
 public static void end(Object opaque,Object result,Throwable failure,long now){
  if(!(opaque instanceof Token t))return;
  synchronized(lock){Column c=t.column;c.last[t.id]=now;
   Action a=t.action;
   if(a!=null&&a.frame==0){if(t.id==23||t.id==25){a.end=now;a.successful=failure==null&&(t.id==25||Boolean.TRUE.equals(result));}if((t.id==24||t.id==26)&&a.serverEnd==0)a.serverEnd=now;if(t.id==21&&a.meshEnd==0)a.meshEnd=now;if((t.id==34||t.id==35)&&a.meshEnd!=0&&a.upload==0)a.upload=now;}
   if(t.id==34&&failure==null){c.activated=now;c.frame=0;c.emitted=false;if(!c.queued&&activated.size()<LIMIT){c.queued=true;activated.addLast(c);pendingFrames=true;}}
  }
 }
 public static void future(Object opaque,Throwable failure,long now){if(opaque instanceof Token t)synchronized(lock){t.column.last[t.id]=now;if(t.vanillaTask&&failure==null){Column c=t.column;c.activated=now;c.frame=0;c.emitted=false;if(!c.queued&&activated.size()<LIMIT){c.queued=true;activated.addLast(c);pendingFrames=true;}Action a=t.action;if(a!=null&&a.frame==0&&a.meshEnd!=0&&a.upload==0)a.upload=now;}}}
 public static boolean actionWindow(){return configured&&System.nanoTime()-lastActionNs<3_000_000_000L;}
 public static void frameStart(){if(!configured)return;long now=System.nanoTime();synchronized(frameLock){frameBegin=now;if(phase.equals("world")&&previousFrame!=0){long ns=now-previousFrame;if(frameCount<frameIntervals.length)frameIntervals[frameCount++]=ns;else frameDropped++;frameWorst=Math.max(frameWorst,ns);}previousFrame=now;}}
 public static void frameStop(){if(!configured||(!pendingFrames&&!actionWindow()))return;long now=System.nanoTime(),body; synchronized(frameLock){body=Math.max(0,now-frameBegin);}synchronized(lock){
  while(!activated.isEmpty()){Column c=activated.removeFirst();c.frame=now;c.queued=false;}pendingFrames=false;
  if(now-lastActionNs<3_000_000_000L)for(Action a:actions){if(a.upload!=0&&a.frame==0)a.frame=now;if(a.frame==0||a.frame==now)if(now-a.start<3_000_000_000L)a.worstFrame=Math.max(a.worstFrame,body);}
 }}
 private static long us(long n){return n==0?-1:(n-origin)/1000;}
 private static long delta(long end,long start){return end==0||start==0?-1:(end-start)/1000;}
 public static void dump(PrintStream out,long now){
  if(!configured)return;List<String> records=new ArrayList<>();
  synchronized(lock){
   for(Action a:actions)if(!a.emitted&&(a.frame!=0||now-a.start>5_000_000_000L)){a.emitted=true;records.add("BLOCK_TRACE {\"epoch\":"+epoch+",\"id\":"+a.id+",\"kind\":"+a.kind+",\"sectionX\":"+a.pos.x+",\"sectionY\":"+a.pos.y+",\"sectionZ\":"+a.pos.z+",\"startUs\":"+us(a.start)+",\"clientCallUs\":"+delta(a.end,a.start)+",\"successfulClientResult\":"+a.successful+",\"serverCompleteFromActionUs\":"+delta(a.serverEnd,a.start)+",\"meshBeginFromActionUs\":"+delta(a.meshStart,a.start)+",\"meshCompleteFromActionUs\":"+delta(a.meshEnd,a.start)+",\"activationFromActionUs\":"+delta(a.upload,a.start)+",\"nextFrameFromActionUs\":"+delta(a.frame,a.start)+",\"worstFrameBodyUs\":"+(a.worstFrame/1000)+",\"scope\":\"logical_game_action_not_physical_pad_edge;_coordinate_correlation;_frame_completion_not_pixel_visibility\"}");}
   int emitted=0;
   for(Column c:chunks.values())if(!c.emitted&&c.frame!=0&&emitted++<24){c.emitted=true;records.add("CHUNK_TRACE {\"epoch\":"+epoch+",\"x\":"+c.pos.x+",\"z\":"+c.pos.z+",\"requestUs\":"+us(c.first[32])+",\"readCompleteUs\":"+us(c.last[15])+",\"decodeCompleteUs\":"+us(c.last[14])+",\"noiseCompleteUs\":"+us(c.last[6])+",\"lightCompleteUs\":"+us(c.last[11])+",\"clientApplyCompleteUs\":"+us(c.last[29])+",\"meshEnqueueUs\":"+us(c.first[20])+",\"meshCompleteUs\":"+us(c.last[21])+",\"sectionActivationUs\":"+us(c.activated)+",\"nextFrameUs\":"+us(c.frame)+",\"requestToNextFrameUs\":"+delta(c.frame,c.first[32])+",\"scope\":\"first_correlated_column_section_activation_not_visibility_proof;_minus1_unknown\"}");}
   records.add("STREAM_TRACE_META {\"epoch\":"+epoch+",\"trackedColumns\":"+chunks.size()+",\"limit\":"+LIMIT+",\"evictions\":"+evictions+",\"observerErrors\":"+errors.get()+"}");
  }
  long[] intervals;long dropped,worst;synchronized(frameLock){intervals=Arrays.copyOf(frameIntervals,frameCount);frameCount=0;dropped=frameDropped;frameDropped=0;worst=frameWorst;frameWorst=0;}
  if(intervals.length>0){Arrays.sort(intervals);long sum=0,slowSum=0;int lows=Math.max(1,(intervals.length+99)/100);for(long n:intervals)sum+=n;for(int i=intervals.length-lows;i<intervals.length;i++)slowSum+=intervals[i];records.add("FRAME_WINDOW {\"elapsedUs\":"+((now-origin)/1000)+",\"phase\":\""+phase+"\",\"intervals\":"+intervals.length+",\"meanFps\":"+(1e9*intervals.length/Math.max(1,sum))+",\"onePercentLowFps\":"+(1e9*lows/Math.max(1,slowSum))+",\"p95Us\":"+(intervals[(int)Math.ceil(intervals.length*.95)-1]/1000)+",\"worstIntervalUs\":"+(worst/1000)+",\"dropped\":"+dropped+",\"scope\":\"render_frame_start_intervals_including_present_caps_waits;_world_and_its_UI;_not_GPU_busy\"}");}
  out.println("MESH_QUEUE "+MeshWorkQueue.snapshot());
  for(String record:records)out.println(record);
 }
}
