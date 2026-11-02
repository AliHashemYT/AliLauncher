package org.ps4java.fabric;
import java.security.*;
import java.util.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;
/** Mixin must see the original runTick/setScreen bodies. Preserve every original instruction,
 * insert the existing Orbis telemetry calls in place, and keep method identity/access unchanged. */
public final class InlineFabricHooks {
 public static byte[] apply(byte[] original){
  try{if(!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(original)).equals("5f28dc1202de488010c9603a8fa88f7ab7c6bd8d180b8c2da7f8e64c51bcb078"))throw new SecurityException("Unknown signed Minecraft class");}catch(NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}
  ClassNode c=new ClassNode(Opcodes.ASM8);new ClassReader(original).accept(c,ClassReader.EXPAND_FRAMES);int patched=0;
  for(MethodNode m:c.methods){
   if(m.name.equals("f")&&m.desc.equals("(Z)V")){inline(c.name,m,true);patched++;}
   if(m.name.equals("a")&&m.desc.equals("(Leuq;)V")){
    int assigned=0;
    for(AbstractInsnNode n:m.instructions.toArray())if(n instanceof FieldInsnNode){FieldInsnNode f=(FieldInsnNode)n;if(f.getOpcode()==Opcodes.PUTFIELD&&f.owner.equals("enn")&&f.name.equals("z")&&f.desc.equals("Leuq;")){m.instructions.insert(n,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","assigned","()V",false));assigned++;}}
    if(assigned<1)throw new SecurityException("No original setScreen assignment");
    inline(c.name,m,false);patched++;
   }
  }
  if(patched!=2)throw new SecurityException("Missing exact original frame/setScreen methods");
  ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);return w.toByteArray();
 }
 private static void inline(String owner,MethodNode m,boolean frame){
  LabelNode start=new LabelNode(),end=new LabelNode(),handler=new LabelNode();InsnList begin=new InsnList();
  if(frame)begin.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","frameStart","()V",false));
  else{begin.add(new VarInsnNode(Opcodes.ALOAD,1));begin.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/FabricEvents","begin","(Ljava/lang/Object;)V",false));}
  begin.add(start);m.instructions.insert(begin);
  for(AbstractInsnNode n:m.instructions.toArray())if(n.getOpcode()==Opcodes.RETURN)m.instructions.insertBefore(n,finish(frame,false));
  m.instructions.add(end);m.instructions.add(handler);
  // Original frames can chop even the screen argument. Handler reads no local values, so TOP
  // for every local is both safe and required across all protected instruction edges.
  m.instructions.add(new FrameNode(Opcodes.F_NEW,0,new Object[0],1,new Object[]{"java/lang/Throwable"}));
  m.instructions.add(finish(frame,true));m.instructions.add(new InsnNode(Opcodes.ATHROW));
  m.tryCatchBlocks.add(new TryCatchBlockNode(start,end,handler,"java/lang/Throwable"));
 }
 private static InsnList finish(boolean frame,boolean failed){
  InsnList x=new InsnList();if(frame)x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","frameStop","()V",false));
  else{x.add(new InsnNode(failed?Opcodes.ICONST_1:Opcodes.ICONST_0));x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/FabricEvents","end","(Z)V",false));}return x;
 }
}
