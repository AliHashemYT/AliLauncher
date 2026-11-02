package org.ps4java.legacy.reference;
import java.nio.file.*;
import java.util.jar.*;
import org.objectweb.asm.*;
/** Host-only diagnostic overlay; adds one name print before Forge ASM5 reads a header. */
public final class TraceForgeHeaders {
 public static void main(String[] args)throws Exception{
  String name="net/minecraftforge/fml/common/asm/transformers/deobf/FMLDeobfuscatingRemapper.class";byte[] original;
  try(JarFile input=new JarFile(args[0])){try(java.io.InputStream in=input.getInputStream(input.getJarEntry(name))){original=in.readAllBytes();}}
  ClassReader reader=new ClassReader(original);ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);
  reader.accept(new ClassVisitor(Opcodes.ASM9,writer){public MethodVisitor visitMethod(int access,String n,String d,String s,String[] e){MethodVisitor base=super.visitMethod(access,n,d,s,e);if(!n.equals("findAndMergeSuperMaps")||!d.equals("(Ljava/lang/String;)V"))return base;return new MethodVisitor(Opcodes.ASM9,base){public void visitTypeInsn(int opcode,String type){if(opcode==Opcodes.NEW&&type.equals("org/objectweb/asm/ClassReader")){super.visitFieldInsn(Opcodes.GETSTATIC,"java/lang/System","err","Ljava/io/PrintStream;");super.visitLdcInsn("FORGE189_HOST_TRACE_HEADER");super.visitMethodInsn(Opcodes.INVOKEVIRTUAL,"java/io/PrintStream","println","(Ljava/lang/String;)V",false);super.visitFieldInsn(Opcodes.GETSTATIC,"java/lang/System","err","Ljava/io/PrintStream;");super.visitVarInsn(Opcodes.ALOAD,1);super.visitMethodInsn(Opcodes.INVOKEVIRTUAL,"java/io/PrintStream","println","(Ljava/lang/String;)V",false);}super.visitTypeInsn(opcode,type);}};}},0);
  try(JarOutputStream out=new JarOutputStream(Files.newOutputStream(Path.of(args[1])))){out.putNextEntry(new JarEntry(name));out.write(writer.toByteArray());out.closeEntry();}
 }
}
