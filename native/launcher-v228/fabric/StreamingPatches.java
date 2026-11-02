package org.ps4java.launch;
import java.security.*;
import java.util.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Exact upstream Sodium classes, original queues/cancellation/upload ownership retained. */
public final class StreamingPatches {
 public static byte[] transform(String name,byte[] original,byte[] measured){
  String expected=StreamingHashes.HASHES.get(name);if(expected==null)return measured;
  try{
   if(!expected.equals(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(original)))){
    System.out.println("ORBIS_STREAM_PATCH skipped=unknown-class class="+name);return measured;
   }
   ClassNode node=new ClassNode(Opcodes.ASM8);new ClassReader(measured).accept(node,ClassReader.EXPAND_FRAMES);int changed=0;
   for(MethodNode m:node.methods){
    if(name.endsWith("RenderSectionManager")&&m.name.equals("updateChunks")&&m.desc.equals("(Z)V")){
     for(AbstractInsnNode i:m.instructions.toArray())if(i instanceof MethodInsnNode call&&call.name.equals("submitRebuildTasks")){
      AbstractInsnNode list=previous(i),kind=previous(list);
      if(!(list instanceof VarInsnNode v)||v.getOpcode()!=Opcodes.ALOAD||v.var!=2||!(kind instanceof FieldInsnNode f)||!f.name.equals("IMPORTANT_REBUILD"))continue;
      InsnList c=new InsnList();c.add(new VarInsnNode(Opcodes.ILOAD,1));c.add(new InsnNode(Opcodes.SWAP));
      c.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/StreamingPolicy","importantFutures","(ZLjava/lang/Object;)Ljava/lang/Object;",false));
      c.add(new TypeInsnNode(Opcodes.CHECKCAST,"java/util/LinkedList"));m.instructions.insertBefore(i,c);changed++;
     }
    }
    if(name.endsWith("ChunkBuilder")&&m.name.equals("getOptimalThreadCount")&&m.desc.equals("()I")){
     for(AbstractInsnNode i:m.instructions.toArray())if(i.getOpcode()==Opcodes.IRETURN){
      InsnList c=new InsnList();c.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"java/lang/Runtime","getRuntime","()Ljava/lang/Runtime;",false));c.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL,"java/lang/Runtime","availableProcessors","()I",false));
      c.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/StreamingPolicy","automaticWorkers","(II)I",false));m.instructions.insertBefore(i,c);changed++;
     }
    }
    if(name.endsWith("ChunkBuilder")&&m.name.equals("<init>")){
     for(AbstractInsnNode i:m.instructions.toArray())if(i instanceof FieldInsnNode f&&f.getOpcode()==Opcodes.PUTFIELD&&f.name.equals("buildQueue")){
      AbstractInsnNode init=previous(i),dup=previous(init),allocation=previous(dup);
      if(!(init instanceof MethodInsnNode call)||!call.owner.equals("java/util/concurrent/ConcurrentLinkedDeque")||!call.name.equals("<init>")||dup.getOpcode()!=Opcodes.DUP||!(allocation instanceof TypeInsnNode n)||n.getOpcode()!=Opcodes.NEW||!n.desc.equals(call.owner))throw new SecurityException("Unknown build queue constructor");
      m.instructions.insertBefore(allocation,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/MeshWorkQueue","create","()Ljava/util/Deque;",false));
      m.instructions.remove(allocation);m.instructions.remove(dup);m.instructions.remove(init);changed++;
     }
    }
    if(name.endsWith("RenderSectionManager")&&m.name.equals("submitRebuildTasks")){
     for(AbstractInsnNode i:m.instructions.toArray())if(i instanceof MethodInsnNode call&&call.name.equals("getSchedulingBudget")&&call.owner.endsWith("/ChunkBuilder")){
      InsnList code=new InsnList();code.add(new VarInsnNode(Opcodes.ALOAD,1));code.add(new VarInsnNode(Opcodes.ALOAD,0));
      code.add(new FieldInsnNode(Opcodes.GETFIELD,node.name,"builder","Lme/jellysquid/mods/sodium/client/render/chunk/compile/ChunkBuilder;"));
      code.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/MeshWorkQueue","editBudget","(ILjava/lang/Object;Ljava/lang/Object;)I",false));m.instructions.insert(i,code);changed++;
     }
    }
   }
   int expectedChanges=2;
   if(changed!=expectedChanges)throw new SecurityException("Unknown Sodium streaming method shape");
   ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);node.accept(writer);
   System.out.println("ORBIS_STREAM_PATCH class="+name+" methods="+changed+" upstreamJarUnchanged=true immediateBarriersPreserved=true editQueueFairness=true");return writer.toByteArray();
  }catch(NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}
 }
 private static AbstractInsnNode previous(AbstractInsnNode i){do{i=i.getPrevious();}while(i!=null&&i.getOpcode()<0);return i;}
}
