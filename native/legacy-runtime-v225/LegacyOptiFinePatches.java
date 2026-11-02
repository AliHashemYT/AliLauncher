package org.ps4java.legacy;
import java.security.*;
import java.util.HexFormat;
import org.objectweb.asm.*;

/** Hash-bound platform adaptation of genuine M5; never a substitute OptiFine implementation. */
public final class LegacyOptiFinePatches {
 private LegacyOptiFinePatches(){}
 public static byte[] transform(byte[] bytes){return transform(bytes,false);}
 public static byte[] transform(byte[] bytes,boolean forgeRemapped){
  ClassReader r=new ClassReader(bytes);if(!r.getClassName().equals("net/optifine/util/TextureUtils"))return bytes;
  if(!Boolean.getBoolean("ps4java.legacy.optifine"))throw new IllegalStateException("OptiFine outside isolated optimized launch");
  String expected=forgeRemapped?"af1dc3d5a6df49445a20cde170b90bc168e1c43fcc82522a17ee95fad80e35f7":"c7d975627d335e49d0faf3f2c62433d1866bc6fe629cfca58c62a3a4bac4989f";
  try{if(!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)).equals(expected))throw new IllegalStateException("Unreviewed OptiFine texture adapter input");}catch(NoSuchAlgorithmException e){throw new AssertionError(e);}
  ClassWriter w=new ClassWriter(0);int[] count={0};r.accept(new ClassVisitor(Opcodes.ASM9,w){public MethodVisitor visitMethod(int a,String n,String d,String s,String[] e){MethodVisitor v=super.visitMethod(a,n,d,s,e);
   boolean size=n.equals("getImageSize")&&d.equals("(Ljava/io/InputStream;Ljava/lang/String;)Ljava/awt/Dimension;"),scale=n.equals("scaleImage")&&d.equals("(Ljava/awt/image/BufferedImage;I)Ljava/awt/image/BufferedImage;"),texture=n.equals("fixTextureDimensions")&&d.equals("(Ljava/lang/String;Ljava/awt/image/BufferedImage;)Ljava/awt/image/BufferedImage;");
   if(!size&&!scale&&!texture)return v;count[0]++;return new MethodVisitor(Opcodes.ASM9){public void visitEnd(){v.visitCode();v.visitVarInsn(Opcodes.ALOAD,0);v.visitVarInsn(scale?Opcodes.ILOAD:Opcodes.ALOAD,1);v.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyOptiFineImages",size?"size":scale?"scale":"texture",size?d:scale?"(Ljava/lang/Object;I)Ljava/lang/Object;":"(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;",false);if(!size)v.visitTypeInsn(Opcodes.CHECKCAST,"java/awt/image/BufferedImage");v.visitInsn(Opcodes.ARETURN);v.visitMaxs(2,2);v.visitEnd();}};}},0);
  if(count[0]!=3)throw new IllegalStateException("OptiFine texture adapter binding changed");System.out.println("LEGACY189_OPTIFINE texture_dimension_reader=linked_STB headless_texture_scaling=true");return w.toByteArray();
 }
}
