package org.ps4java.legacy.reference;
import org.objectweb.asm.*;

/** Host-only fault injection into the real original initializer; never included in a PKG. */
public final class StartupFailureFixture {
 public static byte[] transform(byte[] bytes){
  ClassReader r=new ClassReader(bytes);if(!r.getClassName().equals("ave"))return bytes;
  ClassWriter w=new ClassWriter(0);r.accept(new ClassVisitor(Opcodes.ASM9,w){public MethodVisitor visitMethod(int a,String n,String d,String s,String[] e){MethodVisitor v=super.visitMethod(a,n,d,s,e);if(!n.equals("am")||!d.equals("()V"))return v;return new MethodVisitor(Opcodes.ASM9){public void visitEnd(){v.visitCode();v.visitTypeInsn(Opcodes.NEW,"java/lang/NoClassDefFoundError");v.visitInsn(Opcodes.DUP);v.visitLdcInsn("REFERENCE_INITIALIZATION_FAILURE_BEFORE_GL");v.visitMethodInsn(Opcodes.INVOKESPECIAL,"java/lang/NoClassDefFoundError","<init>","(Ljava/lang/String;)V",false);v.visitInsn(Opcodes.ATHROW);v.visitMaxs(3,1);v.visitEnd();}};}},0);return w.toByteArray();
 }
}
