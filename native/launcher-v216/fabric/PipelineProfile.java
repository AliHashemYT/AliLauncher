package org.ps4java.launch;
import java.security.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Inline timing only: retain original method names, access, annotations and instructions for Mixins. */
public final class PipelineProfile {
 public record Plan(int id,String name,String descriptor,int detailArgument){}
 public record Entry(String sha256,Plan[] plans){}
 private static final Map<String,Entry> entries=PipelinePlans.entries();
 private static final Set<String> reported=ConcurrentHashMap.newKeySet();
 private static final Set<String> active=ConcurrentHashMap.newKeySet();
 public static Set<String> targets(){return entries.keySet();}
 public static Set<String> installed(){return Set.copyOf(active);}
 public static byte[] transform(String name,byte[] bytes) {
  Entry entry=entries.get(name);if(entry==null||!Boolean.getBoolean("ps4java.chunk.profile"))return bytes;
  try{
   String hash=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
   if(!entry.sha256.equals(hash)){
    if(reported.add(name))System.out.println("PIPELINE_PROFILE skipped=unknown-input class="+name+" originalCodeRetained=true");
    return bytes;
   }
   byte[] result=inline(bytes,entry.plans);
   active.add(name);
   if(reported.add(name))System.out.println("PIPELINE_PROFILE installed class="+name+" methods="+entry.plans.length+" originalNamesAndBodiesRetained=true");
   return result;
  }catch(NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}
 }
 public static byte[] inline(byte[] bytes,Plan[] plans) {
  ClassNode node=new ClassNode(Opcodes.ASM8);new ClassReader(bytes).accept(node,ClassReader.EXPAND_FRAMES);
  for(Plan plan:plans){MethodNode method=null;
   for(MethodNode m:node.methods)if(m.name.equals(plan.name)&&m.desc.equals(plan.descriptor)){if(method!=null)throw new SecurityException("Duplicate stage method");method=m;}
   if(method==null||(method.access&(Opcodes.ACC_ABSTRACT|Opcodes.ACC_NATIVE))!=0||method.name.startsWith("<"))throw new SecurityException("Unknown stage method shape");
   instrument(method,plan);
  }
  ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);node.accept(writer);return writer.toByteArray();
 }
 private static void instrument(MethodNode m,Plan plan) {
  boolean isStatic=(m.access&Opcodes.ACC_STATIC)!=0;InsnList begin=new InsnList();begin.add(new LdcInsnNode(plan.id));
  begin.add(isStatic?new InsnNode(Opcodes.ACONST_NULL):new VarInsnNode(Opcodes.ALOAD,0));
  Type[] args=Type.getArgumentTypes(m.desc);int slot=isStatic?0:1;int detail=-1;
  for(int i=0;i<args.length;i++){if(i==plan.detailArgument&&(args[i].getSort()==Type.OBJECT||args[i].getSort()==Type.ARRAY))detail=slot;slot+=args[i].getSize();}
  if(plan.detailArgument==-2||plan.detailArgument==-3){
   begin.add(new VarInsnNode(Opcodes.ILOAD,isStatic?0:1));begin.add(new VarInsnNode(Opcodes.ILOAD,isStatic?1:2));
   if(plan.detailArgument==-3)begin.add(new VarInsnNode(Opcodes.ILOAD,isStatic?2:3));
   begin.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/StreamTrace",plan.detailArgument==-3?"section":"column",plan.detailArgument==-3?"(III)Ljava/lang/Object;":"(II)Ljava/lang/Object;",false));
  }else begin.add(detail<0?new InsnNode(Opcodes.ACONST_NULL):new VarInsnNode(Opcodes.ALOAD,detail));
  begin.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/ThreadStageSpans","enter","(ILjava/lang/Object;Ljava/lang/Object;)V",false));
  LabelNode start=new LabelNode(),end=new LabelNode(),handler=new LabelNode();begin.add(start);m.instructions.insert(begin);
  for(AbstractInsnNode i:m.instructions.toArray())if(i.getOpcode()>=Opcodes.IRETURN&&i.getOpcode()<=Opcodes.RETURN){
   InsnList stop=new InsnList();boolean object=i.getOpcode()==Opcodes.ARETURN;
   if(object){stop.add(new InsnNode(Opcodes.DUP));stop.add(new LdcInsnNode(plan.id));stop.add(new InsnNode(Opcodes.SWAP));}
   else if(i.getOpcode()==Opcodes.IRETURN&&(plan.id==23||plan.id==24)){stop.add(new InsnNode(Opcodes.DUP));stop.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"java/lang/Boolean","valueOf","(Z)Ljava/lang/Boolean;",false));stop.add(new LdcInsnNode(plan.id));stop.add(new InsnNode(Opcodes.SWAP));}
   else{stop.add(new LdcInsnNode(plan.id));stop.add(new InsnNode(Opcodes.ACONST_NULL));}
   stop.add(new InsnNode(Opcodes.ACONST_NULL));stop.add(finish());m.instructions.insertBefore(i,stop);
  }
  m.instructions.add(end);m.instructions.add(handler);m.instructions.add(new FrameNode(Opcodes.F_NEW,0,new Object[0],1,new Object[]{"java/lang/Throwable"}));
  m.instructions.add(new InsnNode(Opcodes.DUP));m.instructions.add(new LdcInsnNode(plan.id));m.instructions.add(new InsnNode(Opcodes.SWAP));m.instructions.add(new InsnNode(Opcodes.ACONST_NULL));m.instructions.add(new InsnNode(Opcodes.SWAP));m.instructions.add(finish());m.instructions.add(new InsnNode(Opcodes.ATHROW));
  m.tryCatchBlocks.add(new TryCatchBlockNode(start,end,handler,"java/lang/Throwable"));
 }
 private static MethodInsnNode finish(){return new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/ThreadStageSpans","exit","(ILjava/lang/Object;Ljava/lang/Throwable;)V",false);}
}
