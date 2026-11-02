package org.ps4java.launch;
import java.util.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;
/** Hash-gated L1 cache: original light/AO methods remain intact behind a miss/fallback. */
public final class MeshPatches {
 static final String CACHE="org/ps4java/launch/MeshLightCache",FIELD="orbiscraft$lightCache";
 public static byte[] patch(byte[] bytes){
  ClassNode c=new ClassNode(Opcodes.ASM8);new ClassReader(bytes).accept(c,0);if(!c.name.equals("fkq$d"))throw new SecurityException("Wrong mesh cache owner");
  c.fields.add(new FieldNode(Opcodes.ACC_PRIVATE|Opcodes.ACC_FINAL,FIELD,"L"+CACHE+";",null,null));int constructors=0,clear=0,methods=0;List<MethodNode> added=new ArrayList<>();
  for(MethodNode m:c.methods){
   if(m.name.equals("<init>")&&m.desc.equals("()V")){for(AbstractInsnNode n:m.instructions.toArray())if(n.getOpcode()==Opcodes.RETURN){InsnList x=new InsnList();x.add(new VarInsnNode(Opcodes.ALOAD,0));x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,CACHE,"create","()L"+CACHE+";",false));x.add(new FieldInsnNode(Opcodes.PUTFIELD,c.name,FIELD,"L"+CACHE+";"));m.instructions.insertBefore(n,x);constructors++;}}
   if(m.name.equals("b")&&m.desc.equals("()V")){for(AbstractInsnNode n:m.instructions.toArray())if(n.getOpcode()==Opcodes.RETURN){InsnList x=new InsnList();x.add(new VarInsnNode(Opcodes.ALOAD,0));x.add(new FieldInsnNode(Opcodes.GETFIELD,c.name,FIELD,"L"+CACHE+";"));x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,CACHE,"clear","(L"+CACHE+";)V",false));m.instructions.insertBefore(n,x);clear++;}}
   if((m.name.equals("a")&&m.desc.equals("(Ldcb;Lclp;Lgu;)I"))||(m.name.equals("b")&&m.desc.equals("(Ldcb;Lclp;Lgu;)F"))){added.add(wrapper(c.name,m));methods++;}
  }
  if(constructors!=1||clear!=1||methods!=2)throw new SecurityException("Changed vanilla brightness cache shape");c.methods.addAll(added);ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);return w.toByteArray();
 }
 private static MethodNode wrapper(String owner,MethodNode body){
  String original=body.name;boolean floating=body.desc.endsWith("F");String method=floating?"ao":"light";int access=body.access;
  body.name="orbiscraft$original$"+method;body.access=Opcodes.ACC_PRIVATE|Opcodes.ACC_SYNTHETIC;
  MethodNode w=new MethodNode(Opcodes.ASM8,access,original,body.desc,body.signature,body.exceptions.toArray(new String[0]));w.visitCode();Label fallback=new Label(),miss=new Label();
  w.visitFieldInsn(Opcodes.GETSTATIC,CACHE,"enabled","Z");w.visitJumpInsn(Opcodes.IFEQ,fallback);w.visitVarInsn(Opcodes.ALOAD,0);w.visitFieldInsn(Opcodes.GETFIELD,owner,"a","Z");w.visitJumpInsn(Opcodes.IFEQ,fallback);
  w.visitVarInsn(Opcodes.ALOAD,3);w.visitMethodInsn(Opcodes.INVOKEVIRTUAL,"gu","a","()J",false);w.visitVarInsn(Opcodes.LSTORE,4);
  w.visitVarInsn(Opcodes.ALOAD,0);w.visitFieldInsn(Opcodes.GETFIELD,owner,FIELD,"L"+CACHE+";");w.visitVarInsn(Opcodes.LLOAD,4);w.visitMethodInsn(Opcodes.INVOKEVIRTUAL,CACHE,method,floating?"(J)F":"(J)I",false);w.visitVarInsn(floating?Opcodes.FSTORE:Opcodes.ISTORE,6);w.visitVarInsn(floating?Opcodes.FLOAD:Opcodes.ILOAD,6);
  if(floating){w.visitMethodInsn(Opcodes.INVOKESTATIC,"java/lang/Float","isNaN","(F)Z",false);w.visitJumpInsn(Opcodes.IFNE,miss);}else{w.visitLdcInsn(Integer.MAX_VALUE);w.visitJumpInsn(Opcodes.IF_ICMPEQ,miss);}
  w.visitVarInsn(floating?Opcodes.FLOAD:Opcodes.ILOAD,6);w.visitInsn(floating?Opcodes.FRETURN:Opcodes.IRETURN);
  w.visitLabel(miss);w.visitFrame(Opcodes.F_FULL,6,new Object[]{owner,"dcb","clp","gu",Opcodes.LONG,floating?Opcodes.FLOAT:Opcodes.INTEGER},0,null);
  callOriginal(w,owner,body);w.visitVarInsn(floating?Opcodes.FSTORE:Opcodes.ISTORE,6);w.visitVarInsn(Opcodes.ALOAD,0);w.visitFieldInsn(Opcodes.GETFIELD,owner,FIELD,"L"+CACHE+";");w.visitVarInsn(Opcodes.LLOAD,4);w.visitVarInsn(floating?Opcodes.FLOAD:Opcodes.ILOAD,6);w.visitMethodInsn(Opcodes.INVOKEVIRTUAL,CACHE,method,floating?"(JF)V":"(JI)V",false);w.visitVarInsn(floating?Opcodes.FLOAD:Opcodes.ILOAD,6);w.visitInsn(floating?Opcodes.FRETURN:Opcodes.IRETURN);
  w.visitLabel(fallback);w.visitFrame(Opcodes.F_FULL,4,new Object[]{owner,"dcb","clp","gu"},0,null);callOriginal(w,owner,body);w.visitInsn(floating?Opcodes.FRETURN:Opcodes.IRETURN);w.visitMaxs(0,0);w.visitEnd();return w;
 }
 private static void callOriginal(MethodVisitor w,String owner,MethodNode body){for(int i=0;i<4;i++)w.visitVarInsn(Opcodes.ALOAD,i);w.visitMethodInsn(Opcodes.INVOKESPECIAL,owner,body.name,body.desc,false);}
}
