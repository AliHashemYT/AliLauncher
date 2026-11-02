package org.ps4java.launch;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;
/** Coarse upload enqueue and one-shot successful nonzero draw hooks. */
public final class PipelinePatches {
 static final String PIPE="org/ps4java/launch/ChunkPipeline",SOURCE="orbiscraft$traceSource",PENDING="orbiscraft$tracePending";
 public static byte[] patch(String owner,byte[] bytes){
  ClassNode c=new ClassNode(Opcodes.ASM8);new ClassReader(bytes).accept(c,0);int sites=0;
  if(owner.equals("fmp")){
   for(MethodNode m:c.methods)if(m.name.equals("a")&&m.desc.equals("(Leie$b;Leim;)Ljava/util/concurrent/CompletableFuture;")){InsnList x=new InsnList();x.add(new VarInsnNode(Opcodes.ALOAD,1));x.add(new VarInsnNode(Opcodes.ALOAD,2));x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,PIPE,"scheduleUpload","(Ljava/lang/Object;Ljava/lang/Object;)V",false));m.instructions.insert(x);sites++;}
   if(sites!=1)throw new SecurityException("Missing exact upload schedule");
  }else if(owner.equals("eim")){
   c.interfaces.add("org/ps4java/launch/ChunkTraceBuffer");
   c.fields.add(new FieldNode(Opcodes.ACC_PRIVATE|Opcodes.ACC_VOLATILE,SOURCE,"Ljava/lang/Object;",null,null));c.fields.add(new FieldNode(Opcodes.ACC_PRIVATE|Opcodes.ACC_VOLATILE,PENDING,"Ljava/lang/Object;",null,null));
   c.methods.add(accessor(owner,"orbiscraft$source",SOURCE,false));c.methods.add(accessor(owner,"orbiscraft$source",SOURCE,true));c.methods.add(accessor(owner,"orbiscraft$pending",PENDING,true));
   for(MethodNode m:c.methods)if(m.name.equals("c")&&m.desc.equals("()V"))for(AbstractInsnNode n:m.instructions.toArray())if(n.getOpcode()==Opcodes.RETURN){
    InsnList x=new InsnList();LabelNode done=new LabelNode(),empty=new LabelNode();
    x.add(new VarInsnNode(Opcodes.ALOAD,0));x.add(new FieldInsnNode(Opcodes.GETFIELD,owner,"h","I"));x.add(new JumpInsnNode(Opcodes.IFLE,done));
    x.add(new VarInsnNode(Opcodes.ALOAD,0));x.add(new FieldInsnNode(Opcodes.GETFIELD,owner,PENDING,"Ljava/lang/Object;"));x.add(new InsnNode(Opcodes.DUP));x.add(new JumpInsnNode(Opcodes.IFNULL,empty));
    x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,PIPE,"draw","(Ljava/lang/Object;)V",false));x.add(new VarInsnNode(Opcodes.ALOAD,0));x.add(new InsnNode(Opcodes.ACONST_NULL));x.add(new FieldInsnNode(Opcodes.PUTFIELD,owner,PENDING,"Ljava/lang/Object;"));x.add(new JumpInsnNode(Opcodes.GOTO,done));
    x.add(empty);x.add(new FrameNode(Opcodes.F_FULL,1,new Object[]{owner},1,new Object[]{"java/lang/Object"}));x.add(new InsnNode(Opcodes.POP));x.add(done);x.add(new FrameNode(Opcodes.F_FULL,1,new Object[]{owner},0,new Object[]{}));m.instructions.insertBefore(n,x);sites++;
   }
   if(sites!=1)throw new SecurityException("Missing exact nonzero vertex draw");
  }else throw new SecurityException("Unknown pipeline owner");
  ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);return w.toByteArray();
 }
 private static MethodNode accessor(String owner,String name,String field,boolean write){MethodNode m=new MethodNode(Opcodes.ASM8,Opcodes.ACC_PUBLIC|Opcodes.ACC_SYNTHETIC,name,write?"(Ljava/lang/Object;)V":"()Ljava/lang/Object;",null,null);m.visitCode();m.visitVarInsn(Opcodes.ALOAD,0);if(write){m.visitVarInsn(Opcodes.ALOAD,1);m.visitFieldInsn(Opcodes.PUTFIELD,owner,field,"Ljava/lang/Object;");m.visitInsn(Opcodes.RETURN);}else{m.visitFieldInsn(Opcodes.GETFIELD,owner,field,"Ljava/lang/Object;");m.visitInsn(Opcodes.ARETURN);}m.visitMaxs(0,0);m.visitEnd();return m;}
}
