from pathlib import Path
HERE=Path(__file__).parent/'r2'
p=HERE/'ChunkProfileLoader.java';t=p.read_text()
replacements=[
 ('new Plan(3,"a","(Lhs;Lddz;Lcne;Lddx;Ldvu;)V",3)','new Plan(3,"a","(Lhs;Lddz;Lcne;Lddx;Ldvu;)V",3,2)'),
 ('new Plan(4,"a","(Lcng;Lcne;Lddx;)V",2)','new Plan(4,"a","(Lcng;Lcne;Lddx;)V",2,1)'),
 ('new Plan(9,"a","(Lcng;Lddx;Lcne;)V",1)','new Plan(9,"a","(Lcng;Lddx;Lcne;)V",1,2)'),
 ('new Plan(5,"a","(Ldim;Ldhy;Lcne;Lddx;)V",3)','new Plan(5,"a","(Ldim;Ldhy;Lcne;Lddx;)V",3,2)'),
 ('new Plan(6,"a","(Ldim;Lcne;Ldhy;Lddx;II)Lddx;",3)','new Plan(6,"a","(Ldim;Lcne;Ldhy;Lddx;II)Lddx;",3,1)'),
 ('new Plan(7,"a","(Lddx;Ldih;Ldhy;Lcne;Lcnm;Lhr;Ldim;)V",0)','new Plan(7,"a","(Lddx;Ldih;Ldhy;Lcne;Lcnm;Lhr;Ldim;)V",0,3)'),
 ('new Plan(8,"a","(Laim;JLdhy;Lcnm;Lcne;Lddx;Ldhg$a;)V",5)','new Plan(8,"a","(Laim;JLdhy;Lcnm;Lcne;Lddx;Ldhg$a;)V",5,4)')]
for a,b in replacements:assert t.count(a)==1,a;t=t.replace(a,b)
p.write_text(t)
p=HERE/'ChunkPipeline.java';t=p.read_text()
replacements=[
 ('private static long errors,evictions,','private static int reportCursor;\n private static long errors,futureFailures,evictions,'),
 ('final long begin,rev;final int y;','final long begin,rev;long requested;final int y;'),
 ('if(id==28){Token t=current.get();return t==null?null:new Token(28,t.row,System.nanoTime(),t.rev,t.y,null,false);}','if(id==28){Token t=current.get();if(t==null)return null;Token binding=new Token(28,t.row,t.begin,t.rev,t.y,null,false);binding.requested=t.requested;return binding;}'),
 ('if(q!=null)time(2,now-q.begin);','if(q!=null){time(2,now-q.begin);t.requested=q.begin;}'),
 ('if(id==21){r.meshStart=now;','if(id==21){t.requested=prior==null?0:prior.requested;r.meshStart=now;'),
 ('}else errors++;','}else futureFailures++;'),
 ('value.getClass().getMethod("left")','Class.forName("com.mojang.datafixers.util.Either",false,value.getClass().getClassLoader()).getMethod("left")'),
 ('u.mesh.begin>=r.decoded','u.mesh.requested>=r.decoded&&u.mesh.requested>0'),
 ('int emitted=0;for(Row r:chunks.values())if(r.changed!=r.lastEmitted&&emitted++<24){','int emitted=0;Row[] pending=chunks.values().toArray(new Row[0]);int begin=pending.length==0?0:reportCursor%pending.length;for(int index=0;index<pending.length&&emitted<24;index++){Row r=pending[(begin+index)%pending.length];reportCursor=(begin+index+1)%pending.length;if(r.changed==r.lastEmitted)continue;emitted++;')]
for a,b in replacements:assert t.count(a)==1,a;t=t.replace(a,b)
a=r'+",\"meshStartNs\":"+r.meshStart'
b=r'+",\"noiseStartNs\":"+r.noiseStart+",\"noiseEndNs\":"+r.noiseEnd+",\"lightStartNs\":"+r.lightStart+",\"lightEndNs\":"+r.lightEnd+",\"regionReadStartNs\":"+r.readStart+",\"regionReadEndNs\":"+r.readEnd+",\"deserializeStartNs\":"+r.deserializeStart+",\"deserializeEndNs\":"+r.deserializeEnd+",\"serializeStartNs\":"+r.serializeStart+",\"serializeEndNs\":"+r.serializeEnd+",\"meshStartNs\":"+r.meshStart'
assert t.count(a)==1;t=t.replace(a,b)
a=r'+",\"observerErrors\":"+errors'
b=r'+",\"futureFailuresOrUnloadedResults\":"+futureFailures+",\"observerErrors\":"+errors'
assert t.count(a)==1;t=t.replace(a,b)
p.write_text(t)
