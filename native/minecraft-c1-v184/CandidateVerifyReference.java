package org.ps4java.launch;
import java.nio.file.*;
import java.net.*;
import java.util.*;
import java.util.jar.*;
import java.io.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;
import jdk.internal.org.objectweb.asm.util.*;
public final class CandidateVerifyReference {
 static MethodNode method(ClassNode c,String n,String d){return c.methods.stream().filter(m->m.name.equals(n)&&m.desc.equals(d)).findFirst().orElseThrow();}
 static String code(MethodNode m){Textifier p=new Textifier();m.accept(new TraceMethodVisitor(p));StringWriter s=new StringWriter();p.print(new PrintWriter(s));return s.toString();}
 public static void main(String[] args)throws Exception{
  Properties p=new Properties();try(Reader r=Files.newBufferedReader(Path.of(args[0]))){p.load(r);}List<URL> urls=new ArrayList<>();Path game=Path.of(p.getProperty("client"));urls.add(game.toUri().toURL());
  for(int i=0;i<Integer.parseInt(p.getProperty("library.count"));i++)urls.add(Path.of(p.getProperty("library."+i)).toUri().toURL());urls.add(Path.of(args[1]).toUri().toURL());
  ClassLoader loader=ChunkProfileLoader.create(urls.toArray(URL[]::new),CandidateVerifyReference.class.getClassLoader());
  String[] owners={"net.minecraft.server.MinecraftServer","ddy","dhn","aii","dey","dfe","dfd","dec","fmp$c$b","eim","dcb","enq$a","enn","fkq$d","fmp","ahr","feu","fmp$c"};
  for(String owner:owners){Class<?> c=Class.forName(owner,false,loader);c.getDeclaredConstructors();c.getDeclaredMethods();System.out.println("TARGET_CLASS_VERIFY "+owner);}
  try(JarFile jar=new JarFile(game.toFile())){byte[] raw;try(InputStream in=jar.getInputStream(jar.getJarEntry("fkq$d.class"))){raw=in.readAllBytes();}
   byte[] patched=ChunkProfileLoader.instrumentIfPlanned("fkq$d",raw);ClassNode a=new ClassNode(Opcodes.ASM8),b=new ClassNode(Opcodes.ASM8);new ClassReader(raw).accept(a,0);new ClassReader(patched).accept(b,0);
   if(!code(method(a,"a","(Ldcb;Lclp;Lgu;)I")).equals(code(method(b,"orbiscraft$original$light","(Ldcb;Lclp;Lgu;)I"))))throw new AssertionError("Original light calculation body changed");
   if(!code(method(a,"b","(Ldcb;Lclp;Lgu;)F")).equals(code(method(b,"orbiscraft$original$ao","(Ldcb;Lclp;Lgu;)F"))))throw new AssertionError("Original AO calculation body changed");
   raw[raw.length/2]^=1;boolean rejected=false;try{ChunkProfileLoader.instrumentIfPlanned("fkq$d",raw);}catch(SecurityException expected){rejected=true;}if(!rejected)throw new AssertionError("Changed class hash accepted");
  }
  System.out.println("CANDIDATE_VERIFY_PASS classes="+owners.length+" originalLightAndAoBodiesPreserved=true unknownHashRejected=true actualGpuExecution=false");
 }
}
