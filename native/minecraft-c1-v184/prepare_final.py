from pathlib import Path
HERE=Path(__file__).parent;p=HERE/'r2/ChunkPipeline.java';t=p.read_text()
t=t.replace('private static final Object LOCK=new Object();','private static final Object LOCK=new Object();\n private static final java.util.concurrent.atomic.AtomicLong observationWallNs=new java.util.concurrent.atomic.AtomicLong();private static volatile long lastReportWallNs;')
needle=' public static Object enter(int id,Object receiver,Object detail,Object world){'
assert t.count(needle)==1
t=t.replace(needle,''' public static Object enter(int id,Object receiver,Object detail,Object world){if(id==28&&current.get()==null)return null;long start=System.nanoTime();try{return enterObserved(id,receiver,detail,world);}finally{observationWallNs.addAndGet(System.nanoTime()-start);}}
 private static Object enterObserved(int id,Object receiver,Object detail,Object world){''')
needle=' public static void exit(Object marker,Object result,Throwable failure){';assert t.count(needle)==1
t=t.replace(needle,''' public static void exit(Object marker,Object result,Throwable failure){if(marker==null)return;long start=System.nanoTime();try{exitObserved(marker,result,failure);}finally{observationWallNs.addAndGet(System.nanoTime()-start);}}
 private static void exitObserved(Object marker,Object result,Throwable failure){''')
t=t.replace(' public static void report(PrintStream out,long elapsedMs){',' public static void report(PrintStream out,long elapsedMs){\n  long reportStart=System.nanoTime();')
needle='  for(String line:lines)out.println(line);';assert t.count(needle)==1
t=t.replace(needle,'''  long a,b,c,ns; synchronized(LOCK){a=framesOver50Ms;b=framesOver100Ms;c=framesOver250Ms;ns=longFrameTimeNs;}
  lines.add("CHUNK_FRAME_STALLS {\\\"elapsedMs\\\":"+elapsedMs+",\\\"over50Ms\\\":"+a+",\\\"over100Ms\\\":"+b+",\\\"over250Ms\\\":"+c+",\\\"timeInOver50MsFramesNs\\\":"+ns+",\\\"observerEnterExitWallNsIncludesLocks\\\":"+observationWallNs.get()+",\\\"previousReportWallNs\\\":"+lastReportWallNs+",\\\"scope\\\":\\\"world_tagged_frame_intervals_not_proof_player_stopped_due_to_missing_terrain\\\"}");
  for(String line:lines)out.println(line);lastReportWallNs=System.nanoTime()-reportStart;''')
p.write_text(t)
t=(HERE/'build_streaming_v3.py').read_text().replace('minecraft-c1-build-1.84-v3.json','minecraft-c1-build-1.84-v4.json')
t=t.replace('configProfile=bind(profilepath),','configProfile=bind(profilepath),heapExperimentProfile=bind(profilepath),')
(HERE/'build_streaming_final_v4.py').write_text(t)
