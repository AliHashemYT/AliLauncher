"""Bind coarse method wrappers to exact local original class bytes and Yarn descriptors."""
from pathlib import Path
import json,zipfile,hashlib
ROOT=Path(__file__).resolve().parents[2];DST=ROOT/'native/minecraft-c1-v180'
plans=[
('net/minecraft/server/MinecraftServer',0,'n_','()V',-1),
('net/minecraft/server/MinecraftServer',1,'a','(Laio;)V',-1),
('net/minecraft/server/MinecraftServer',2,'b','(Laio;)V',-1),
('ddy',3,'a','(Lhs;Lddz;Lcne;Lddx;Ldvu;)V',3),
('ddy',4,'a','(Lcng;Lcne;Lddx;)V',2),
('dhn',5,'a','(Ldim;Ldhy;Lcne;Lddx;)V',3),
('dhn',6,'a','(Ldim;Lcne;Ldhy;Lddx;II)Lddx;',3),
('dhn',7,'a','(Lddx;Ldih;Ldhy;Lcne;Lcnm;Lhr;Ldim;)V',0),
('dhn',8,'a','(Laim;JLdhy;Lcnm;Lcne;Lddx;Ldhg$a;)V',5),
('ddy',9,'a','(Lcng;Lddx;Lcne;)V',1),
('aii',10,'a','(Lddx;Z)Ljava/util/concurrent/CompletableFuture;',0),
('aii',11,'b','(Lddx;Z)Ljava/util/concurrent/CompletableFuture;',0),
('aii',12,'b','()V',-1),
('dey',13,'a','(Laif;Lddx;)Lqr;',1),
('dey',14,'a','(Laif;Lbqz;Lclt;Lqr;)Ldes;',2),
('dfe',15,'a','(Lclt;)Lqr;',0),
('dfd',16,'a','(Lclt;Ljava/nio/ByteBuffer;)V',0),
('dfd',17,'a','()V',-1),
('dec',18,'a','(Laif;Ldvu;Laii;Ljava/util/function/Function;Lddx;)Ljava/util/concurrent/CompletableFuture;',4),
('dec',19,'a','(Ljava/util/concurrent/Executor;Laif;Lddy;Ldvu;Laii;Ljava/util/function/Function;Ljava/util/List;)Ljava/util/concurrent/CompletableFuture;',6),
]
jar=ROOT/'.deps/gradle-cache/caches/fabric-loom/1.20.1/minecraft-client.jar'
lines=['    static {']
with zipfile.ZipFile(jar)as z:
 for owner in dict.fromkeys(p[0]for p in plans):
  sha=hashlib.sha256(z.read(owner+'.class')).hexdigest()
  lines+=['        HASHES.put('+json.dumps(owner)+','+json.dumps(sha)+');','        PLANS.put('+json.dumps(owner)+',new Plan[]{'+','.join('new Plan('+str(i)+','+json.dumps(n)+','+json.dumps(d)+','+str(a)+')'for o,i,n,d,a in plans if o==owner)+'});']
lines+=['    }']
p=DST/'ChunkProfileLoader.java';t=p.read_text(encoding='utf-8');assert t.count('    // GENERATED_MANIFEST')==1;p.write_text(t.replace('    // GENERATED_MANIFEST','\n'.join(lines)),encoding='utf-8')
(DST/'chunk-plan.json').write_text(json.dumps(dict(classJar=str(jar.resolve()),methods=plans,instrumentationOnly=True,algorithmChanged=False),indent=2)+'\n',encoding='utf-8')
print('Bound',len(plans),'coarse hooks')
