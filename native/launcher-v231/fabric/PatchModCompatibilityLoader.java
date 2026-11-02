package org.ps4java.fabric;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.util.jar.*;
import java.security.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;

/** Add two raw-byte hook calls to the already ported Knot delegate; no mod/game JAR rewrite. */
public final class PatchModCompatibilityLoader {
 public static void main(String[] args) throws Exception {
  if(args.length!=3)throw new IllegalArgumentException("input output expected delegate hash");
  Path output=Path.of(args[1]);if(Files.exists(output))throw new IOException("Absent output required");
  String path="net/fabricmc/loader/impl/launch/knot/KnotClassDelegate.class";int changed=0;
  try(JarFile jar=new JarFile(args[0],true);JarOutputStream out=new JarOutputStream(Files.newOutputStream(output,StandardOpenOption.CREATE_NEW))){
   for(Enumeration<JarEntry> e=jar.entries();e.hasMoreElements();){JarEntry entry=e.nextElement();byte[] bytes;
    try(InputStream in=jar.getInputStream(entry)){bytes=in.readAllBytes();}
    if(entry.getName().equals(path)){
     if(!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)).equals(args[2]))throw new SecurityException("Unknown Knot delegate");
     ClassNode node=new ClassNode(Opcodes.ASM9);new ClassReader(bytes).accept(node,0);
     for(MethodNode method:node.methods)if(method.name.equals("getPreMixinClassByteArray")&&method.desc.equals("(Ljava/lang/String;Z)[B")){
      for(AbstractInsnNode i=method.instructions.getFirst();i!=null;i=i.getNext())if(i instanceof MethodInsnNode call&&call.name.equals("getRawClassByteArray")&&call.desc.equals("(Ljava/lang/String;Z)[B")){
       InsnList code=new InsnList();code.add(new VarInsnNode(Opcodes.ALOAD,1));code.add(new InsnNode(Opcodes.SWAP));
       code.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/ModCompatibility","transform","(Ljava/lang/String;[B)[B",false));method.instructions.insert(i,code);changed++;
      }
     }
     ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);node.accept(writer);bytes=writer.toByteArray();
    }
    JarEntry copy=new JarEntry(entry.getName());copy.setTime(0);out.putNextEntry(copy);out.write(bytes);out.closeEntry();
   }
  }catch(Throwable failure){Files.deleteIfExists(output);throw failure;}
  if(changed!=2){Files.deleteIfExists(output);throw new SecurityException("Expected two raw-byte call sites");}
  System.out.println("KNOT_MOD_COMPAT_PASS rawByteHookSites=2 normalFabricMixinOrderPreserved=true");
 }
}
