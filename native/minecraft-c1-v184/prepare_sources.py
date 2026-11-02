from pathlib import Path
import json,hashlib,zipfile
from common import ROOT,HERE
b=json.loads((ROOT/'artifacts/minecraft-c1-build-1.83-v2.json').read_text())
for row in b['javaSources']:
 p=Path(row['path'])
 if p.name=='PaletteCodecCache.java':continue
 q=HERE/p.name;assert not q.exists();q.write_bytes(p.read_bytes())
jar=ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar'
with zipfile.ZipFile(jar)as z:hashes={n:hashlib.sha256(z.read(n+'.class')).hexdigest()for n in ['fkq$d','fmp','ahr','feu','fmp$c','eim']}
def edit(p,a,b):
 t=p.read_text();assert t.count(a)==1,(p.name,a,t.count(a));p.write_text(t.replace(a,b))
p=HERE/'GameplayPatches.java'
edit(p,'    private static volatile boolean graphicsNotice;','    private static volatile boolean graphicsNotice;')
t=p.read_text();at='    static {\n';assert t.count(at)==1
t=t.replace(at,at+''.join('        HASHES.put("'+n+'","'+hashes[n]+'");\n'for n in ['fkq$d','fmp','eim']),1)
t=t.replace('if(!planned(owner))return bytes;','if(!planned(owner))return bytes;\n        if(owner.equals("fkq$d"))return MeshPatches.patch(bytes);\n        if(owner.equals("fmp")||owner.equals("eim"))return PipelinePatches.patch(owner,bytes);')
t=t.replace('nextReport=now+10_000_000_000L;','nextReport=now+10_000_000_000L;\n        MeshLightCache.report(out);ChunkPipeline.report(out,(now-ChunkPipeline.originNs)/1000000L);')
p.write_text(t)
p=HERE/'ChunkProfileLoader.java';t=p.read_text()
t=t.replace('final int id,arg;','final int id,arg,worldArg;').replace('Plan(int i,String n,String d,int a){id=i;name=n;desc=d;arg=a;}','Plan(int i,String n,String d,int a){this(i,n,d,a,-1);}Plan(int i,String n,String d,int a,int w){id=i;name=n;desc=d;arg=a;worldArg=w;}')
t=t.replace('new Plan(13,"a","(Laif;Lddx;)Lqr;",1)','new Plan(13,"a","(Laif;Lddx;)Lqr;",1,0)').replace('new Plan(14,"a","(Laif;Lbqz;Lclt;Lqr;)Ldes;",2)','new Plan(14,"a","(Laif;Lbqz;Lclt;Lqr;)Ldes;",2,0)')
t=t.replace('new Plan(18,"a","(Laif;Ldvu;Laii;Ljava/util/function/Function;Lddx;)Ljava/util/concurrent/CompletableFuture;",4)','new Plan(18,"a","(Laif;Ldvu;Laii;Ljava/util/function/Function;Lddx;)Ljava/util/concurrent/CompletableFuture;",4,0)')
t=t.replace('new Plan(19,"a","(Ljava/util/concurrent/Executor;Laif;Lddy;Ldvu;Laii;Ljava/util/function/Function;Ljava/util/List;)Ljava/util/concurrent/CompletableFuture;",6)','new Plan(19,"a","(Ljava/util/concurrent/Executor;Laif;Lddy;Ldvu;Laii;Ljava/util/function/Function;Ljava/util/List;)Ljava/util/concurrent/CompletableFuture;",6,1)')
t=t.replace('new Plan(22,"a","(Leie$b;)V",-1)','new Plan(22,"a","(Leie$b;)V",0)')
needle='    public static URLClassLoader create'
extra='    static {\n'
for owner,plans in [
 ('ahr','new Plan(23,"a","(Lahp;Ldec;)Ljava/util/concurrent/CompletableFuture;",0),new Plan(24,"a","(Laig;Lorg/apache/commons/lang3/mutable/MutableObject;Ldei;)V",2)'),
 ('feu','new Plan(25,"a","(IILsf;Lqr;Ljava/util/function/Consumer;)Ldei;",-2),new Plan(31,"d","(II)V",-2)'),
 ('fmp','new Plan(26,"a","(Lfmp$c$a;)V",0)'),
 ('fmp$c','new Plan(28,"a","(Lfkf;)Leim;",-1)')]:
 extra+='        HASHES.put("'+owner+'","'+hashes[owner]+'");PLANS.put("'+owner+'",new Plan[]{'+plans+'});\n'
extra+='    }\n'
t=t.replace(needle,extra+needle)
needle='if(plan.arg>=0&&plan.arg<arguments.length'
t=t.replace(needle,'if(plan.arg==-2){wPosition(v,slots);}else '+needle)
needle='        w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/ChunkTimings","enter","(ILjava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;",false);'
assert needle in t
t=t.replace(needle,'        if(plan.worldArg>=0)w.visitVarInsn(Opcodes.ALOAD,slots[plan.worldArg]);else w.visitInsn(Opcodes.ACONST_NULL);\n        w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/ChunkTimings","enter","(ILjava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;",false);')
t=t.replace('    private static void value(', '    private static void wPosition(MethodVisitor v,int[] slots){v.visitVarInsn(Opcodes.ILOAD,slots[0]);v.visitVarInsn(Opcodes.ILOAD,slots[1]);v.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/ChunkPipeline","position","(II)Ljava/lang/Object;",false);}\n    private static void value(')
p.write_text(t)
p=HERE/'ChunkTimings.java';t=p.read_text()
t=t.replace('"gpu.vertexUpload"};','"gpu.vertexUpload","server.request","server.send","client.decode","mesh.enqueue","mesh.uploadSchedule","mesh.bufferBind","unused29","unused30","client.unload"};')
t=t.replace('private static final AtomicLong loadingCalls=', 'private static final AtomicLong uploadSamples=new AtomicLong();\n    private static final AtomicLong loadingCalls=')
t=t.replace('static final class Span {','static final class PipelineOnly {final Object token;PipelineOnly(Object token){this.token=token;}}\n    static final class Span {Object pipeline;')
t=t.replace('public static void phase(String value,long now){phase=value;','public static void phase(String value,long now){ChunkPipeline.phase(value);phase=value;')
t=t.replace('public static Object enter(int id,Object receiver,Object detail){','public static Object enter(int id,Object receiver,Object detail){return enter(id,receiver,detail,null);}\n    public static Object enter(int id,Object receiver,Object detail,Object world){')
needle='        long overheadStart=System.nanoTime();\n        try {'
replacement='        Object pipeline=ChunkPipeline.enter(id,receiver,detail,world);\n        if(id==28||(id==22&&(uploadSamples.incrementAndGet()&15)!=0))return pipeline==null?null:new PipelineOnly(pipeline);\n        long overheadStart=System.nanoTime();\n        try {'
assert t.count(needle)==2
t=t.replace(needle,replacement,1)
t=t.replace('return new Span(r,id,now,c);','Span span=new Span(r,id,now,c);span.pipeline=pipeline;return span;')
t=t.replace('        if(!(token instanceof Span))return;','        if(token instanceof PipelineOnly){ChunkPipeline.exit(((PipelineOnly)token).token,result,error);return;}\n        if(!(token instanceof Span))return;\n        ChunkPipeline.exit(((Span)token).pipeline,result,error);')
t=t.replace('\\"countsAreMethodCallsNotUniqueChunks\\":true','\\"gpuUploadTimingSampleDivisor\\":16,\\"countsAreMethodCallsNotUniqueChunks\\":true')
p.write_text(t)
p=HERE/'TransitionHooks.java';t=p.read_text();t=t.replace('public static void frameStart(){','public static void frameStart(){ChunkPipeline.frameStart();').replace('public static void frameStop(){','public static void frameStop(){ChunkPipeline.frameStop();');p.write_text(t)
p=HERE/'RealMinecraftStart.java';t=p.read_text().replace('            HeapExperiment.run();','            HeapExperiment.run();\n            MeshLightCache.configure();')
t=t.replace('            ChunkTimings.configure(events,startedNanos);','            ChunkPipeline.originNs=startedNanos;\n            ChunkTimings.configure(events,startedNanos);')
t=t.replace('performance.observe(client,current,world,now);','ChunkPipeline.route(player.get(client));performance.observe(client,current,world,now);')
p.write_text(t)
print('Prepared exact guarded mesh and streaming source changes')
