package org.ps4java.fabric;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.util.jar.*;
import java.security.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
/** Narrow resource-root adaptation. Existing Knot ownership/Mixin patch is retained. */
public final class PatchModRoots {
 public static void main(String[]args)throws Exception{
  if(args.length!=3)throw new IllegalArgumentException("input output expected class SHA256");
  Path output=Path.of(args[1]);if(Files.exists(output))throw new IOException("Absent output required");
  String path="net/fabricmc/loader/impl/ModContainerImpl.class";int patched=0;
  try(JarFile jar=new JarFile(args[0],true);JarOutputStream out=new JarOutputStream(Files.newOutputStream(output,StandardOpenOption.CREATE_NEW))){
   for(Enumeration<JarEntry> e=jar.entries();e.hasMoreElements();){JarEntry entry=e.nextElement();byte[] bytes;
    try(InputStream in=jar.getInputStream(entry)){bytes=in.readAllBytes();}
    if(entry.getName().equals(path)){
     if(!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)).equals(args[2]))throw new SecurityException("Unknown upstream resource-root class");
     ClassNode node=new ClassNode(Opcodes.ASM9);new ClassReader(bytes).accept(node,0);
     for(MethodNode m:node.methods)if(m.name.equals("obtainRootPath")&&m.desc.equals("(Ljava/nio/file/Path;)Ljava/nio/file/Path;")){
      InsnList code=new InsnList();LabelNode normal=new LabelNode();
      code.add(new LdcInsnNode("ps4java.fabric.boundedJarChannels"));code.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"java/lang/Boolean","getBoolean","(Ljava/lang/String;)Z",false));code.add(new JumpInsnNode(Opcodes.IFEQ,normal));code.add(new VarInsnNode(Opcodes.ALOAD,0));code.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/ModResourceRoots","root","(Ljava/nio/file/Path;)Ljava/nio/file/Path;",false));code.add(new InsnNode(Opcodes.ARETURN));code.add(normal);code.add(new FrameNode(Opcodes.F_SAME,0,null,0,null));m.instructions.insert(code);patched++;
     }
     ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);node.accept(writer);bytes=writer.toByteArray();
    }
    JarEntry copy=new JarEntry(entry.getName());copy.setTime(0);out.putNextEntry(copy);out.write(bytes);out.closeEntry();
   }
  }catch(Throwable failure){Files.deleteIfExists(output);throw failure;}
  if(patched!=1){Files.deleteIfExists(output);throw new SecurityException("Expected one resource-root method");}
  System.out.println("MOD_ROOT_PATCH oneMethod=true originalCodeSourceAndKnotUnchanged=true featureGated=true");
 }
}
