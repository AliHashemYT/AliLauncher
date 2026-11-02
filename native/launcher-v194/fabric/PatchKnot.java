package org.ps4java.fabric;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.util.jar.*;
import java.security.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
/** Narrow class-ownership port: real game/mod classes still use Knot/Mixin. Existing
 * statically registered Orbis LWJGL + callback JNI classes must remain VM-parent owned. */
public final class PatchKnot {
 public static void main(String[] args)throws Exception{
  if(args.length!=3)throw new IllegalArgumentException("input output expected delegate sha256");
  Path output=Path.of(args[1]);if(Files.exists(output))throw new IOException("Absent output required");
  String path="net/fabricmc/loader/impl/launch/knot/KnotClassDelegate.class";int patched=0;
  try(JarFile jar=new JarFile(args[0],true);JarOutputStream out=new JarOutputStream(Files.newOutputStream(output,StandardOpenOption.CREATE_NEW))){
   for(Enumeration<JarEntry> e=jar.entries();e.hasMoreElements();){JarEntry entry=e.nextElement();byte[] bytes;
    try(InputStream in=jar.getInputStream(entry)){bytes=in.readAllBytes();}
    String upper=entry.getName().toUpperCase(Locale.ROOT);
    if(upper.startsWith("META-INF/")&&(upper.endsWith(".SF")||upper.endsWith(".RSA")||upper.endsWith(".DSA")||upper.endsWith(".EC")||upper.startsWith("META-INF/SIG-")))continue;
    if(upper.equals("META-INF/MANIFEST.MF")){Manifest original=new Manifest(new ByteArrayInputStream(bytes)),local=new Manifest();local.getMainAttributes().putAll(original.getMainAttributes());local.getMainAttributes().remove(Attributes.Name.SIGNATURE_VERSION);ByteArrayOutputStream m=new ByteArrayOutputStream();local.write(m);bytes=m.toByteArray();}
    if(entry.getName().equals(path)){
     if(!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)).equals(args[2]))throw new SecurityException("Unknown upstream Knot delegate");
     ClassNode node=new ClassNode(Opcodes.ASM9);new ClassReader(bytes).accept(node,0);
     for(MethodNode method:node.methods)if(method.name.equals("loadClass")&&method.desc.equals("(Ljava/lang/String;Z)Ljava/lang/Class;")){
      LabelNode parent=new LabelNode(),fallback=new LabelNode();InsnList code=new InsnList();
      for(String prefix:new String[]{"org.lwjgl.","org.ps4java.launch."}){
       code.add(new VarInsnNode(Opcodes.ALOAD,1));code.add(new LdcInsnNode(prefix));code.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL,"java/lang/String","startsWith","(Ljava/lang/String;)Z",false));code.add(new JumpInsnNode(Opcodes.IFNE,parent));
      }
      code.add(new JumpInsnNode(Opcodes.GOTO,fallback));code.add(parent);code.add(new FrameNode(Opcodes.F_SAME,0,null,0,null));
      code.add(new VarInsnNode(Opcodes.ALOAD,0));code.add(new FieldInsnNode(Opcodes.GETFIELD,node.name,"parentClassLoader","Ljava/lang/ClassLoader;"));code.add(new VarInsnNode(Opcodes.ALOAD,1));code.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL,"java/lang/ClassLoader","loadClass","(Ljava/lang/String;)Ljava/lang/Class;",false));code.add(new InsnNode(Opcodes.ARETURN));
      code.add(fallback);code.add(new FrameNode(Opcodes.F_SAME,0,null,0,null));method.instructions.insert(code);patched++;
     }
     ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);node.accept(writer);bytes=writer.toByteArray();
    }
    JarEntry copy=new JarEntry(entry.getName());copy.setTime(0);out.putNextEntry(copy);out.write(bytes);out.closeEntry();
   }
  }catch(Throwable failure){Files.deleteIfExists(output);throw failure;}
  if(patched!=1){Files.deleteIfExists(output);throw new SecurityException("Expected one exact classloader method");}
  System.out.println("KNOT_ORBIS_PATCH parentPrefixes=org.lwjgl.,org.ps4java.launch. gameAndModChildFirstPreserved=true methodsChanged=1");
 }
}
