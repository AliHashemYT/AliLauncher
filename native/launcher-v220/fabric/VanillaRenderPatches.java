package org.ps4java.launch;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Only the signed/hash-checked Vanilla compileChunks call site, never global sync barriers. */
public final class VanillaRenderPatches {
 public static byte[] transform(String owner,byte[] bytes){
  if(!owner.equals("fjv"))return bytes;
  ClassNode c=new ClassNode(Opcodes.ASM8);new ClassReader(bytes).accept(c,ClassReader.EXPAND_FRAMES);int changes=0;
  String bridge="orbiscraft$nearbyRebuild";
  for(MethodNode m:c.methods)if(m.name.equals("c")&&m.desc.equals("(Lemz;)V"))for(AbstractInsnNode i:m.instructions.toArray())if(i instanceof MethodInsnNode call&&call.owner.equals("fmp")&&call.name.equals("a")&&call.desc.equals("(Lfmp$c;Lfms;)V")){
   m.instructions.set(call,new MethodInsnNode(Opcodes.INVOKESTATIC,"fjv",bridge,"(Lfmp;Lfmp$c;Lfms;)V",false));changes++;
  }
  if(changes!=1)throw new SecurityException("Unknown Vanilla nearby compile site");
  MethodNode m=new MethodNode(Opcodes.ASM8,Opcodes.ACC_PRIVATE|Opcodes.ACC_STATIC|Opcodes.ACC_SYNTHETIC,bridge,"(Lfmp;Lfmp$c;Lfms;)V",null,null);
  m.visitCode();Label sync=new Label();m.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/StreamingPolicy","vanillaAsync","()Z",false);m.visitJumpInsn(Opcodes.IFEQ,sync);
  // The normal async path uses the existing high-priority/cancellation/buffer pool machinery.
  m.visitVarInsn(Opcodes.ALOAD,1);m.visitVarInsn(Opcodes.ALOAD,0);m.visitVarInsn(Opcodes.ALOAD,2);m.visitMethodInsn(Opcodes.INVOKEVIRTUAL,"fmp$c","a","(Lfmp;Lfms;)V",false);m.visitInsn(Opcodes.RETURN);
  m.visitLabel(sync);m.visitFrame(Opcodes.F_SAME,0,null,0,null);m.visitVarInsn(Opcodes.ALOAD,0);m.visitVarInsn(Opcodes.ALOAD,1);m.visitVarInsn(Opcodes.ALOAD,2);m.visitMethodInsn(Opcodes.INVOKEVIRTUAL,"fmp","a","(Lfmp$c;Lfms;)V",false);m.visitInsn(Opcodes.RETURN);m.visitMaxs(0,0);m.visitEnd();c.methods.add(m);
  ClassWriter out=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(out);System.out.println("ORBIS_VANILLA_NEARBY_ASYNC installed=true explicitSyncElsewhereUnchanged=true");return out.toByteArray();
 }
}
