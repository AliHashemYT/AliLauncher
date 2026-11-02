import java.lang.instrument.*;
import java.nio.file.*;
import java.security.ProtectionDomain;
import java.util.*;
import jdk.internal.org.objectweb.asm.*;
/** Host test only: reject desktop classes and natives absent on the target. */
public final class WorldModuleAgent {
 public static void premain(String argument,Instrumentation instrumentation)throws Exception {
  Set<String> available=new HashSet<>(Files.readAllLines(Path.of(argument)));
  instrumentation.addTransformer(new ClassFileTransformer(){
   public byte[] transform(ClassLoader loader,String name,Class<?> type,ProtectionDomain domain,byte[] bytes){
    if(name==null||!(name.startsWith("java/awt/")||name.startsWith("javax/imageio/")||name.startsWith("javax/swing/")||name.startsWith("sun/awt/")||name.startsWith("sun/java2d/")||name.startsWith("com/sun/imageio/")))return null;
    if(!available.contains(name)){System.err.println("TARGET_MISSING_DESKTOP_CLASS "+name);return new byte[]{0};}
    ClassReader reader=new ClassReader(bytes);ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);
    reader.accept(new ClassVisitor(Opcodes.ASM8,writer){
     public MethodVisitor visitMethod(int access,String method,String descriptor,String signature,String[] exceptions){
      if((access&Opcodes.ACC_NATIVE)==0)return super.visitMethod(access,method,descriptor,signature,exceptions);
      MethodVisitor v=super.visitMethod(access&~Opcodes.ACC_NATIVE,method,descriptor,signature,exceptions);
      v.visitCode();v.visitTypeInsn(Opcodes.NEW,"java/lang/UnsatisfiedLinkError");v.visitInsn(Opcodes.DUP);v.visitLdcInsn("TARGET_UNPORTED_DESKTOP_NATIVE "+name+"."+method+descriptor);v.visitMethodInsn(Opcodes.INVOKESPECIAL,"java/lang/UnsatisfiedLinkError","<init>","(Ljava/lang/String;)V",false);v.visitInsn(Opcodes.ATHROW);v.visitMaxs(3,0);v.visitEnd();return null;
     }
    },0);return writer.toByteArray();
   }
  });
 }
}
