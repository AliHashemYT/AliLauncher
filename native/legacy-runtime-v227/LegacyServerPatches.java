package org.ps4java.legacy;
import java.security.*;import java.util.*;
import org.objectweb.asm.*;import org.objectweb.asm.tree.*;import org.objectweb.asm.commons.AdviceAdapter;
/** Narrow final Forge/M5 adaptation. Terrain generation, save writes and render distance are retained. */
public final class LegacyServerPatches{
 private LegacyServerPatches(){}
 private static final Map<String,String> HASHES=Map.ofEntries(
  Map.entry("net/minecraft/world/WorldServer","9475ba163d2b33c1460a0f317e3d7967ca7ad64d63c29271f6be48fb4a8eb87b"),
  Map.entry("net/minecraft/world/chunk/Chunk","e243232b0edacd95cff24d385e0a00f812e24be7838e98a6ed5aeab8ac4fa6dc"),
  Map.entry("net/minecraft/world/gen/ChunkProviderGenerate","154cbd206684c7cfd8d812d7d342f4c3a3a3ed963eca18d38620074098641490"),
  Map.entry("net/minecraft/world/gen/ChunkProviderServer","9d05b521271e370152aaeb6508c3bbed2c3f681f6c3b360e71568477bb40cce0"),
  Map.entry("net/minecraft/world/chunk/storage/AnvilChunkLoader","d24ecf892f2efa5c8275ad96306003393ded9e784f900d68520cff54fd371c01"));
 public static byte[] transform(byte[] input){
  ClassReader r=new ClassReader(input);String type=r.getClassName();String pin=HASHES.get(type);if(pin==null)return input;
  try{String actual=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(input));if(!actual.equals(pin))throw new IllegalStateException("Unreviewed Forge server-work class "+type+" sha256="+actual);}catch(NoSuchAlgorithmException e){throw new AssertionError(e);}
  ClassNode c=new ClassNode(Opcodes.ASM9);r.accept(c,0);int checkpoint=0,index=0,query=0;
  if(type.equals("net/minecraft/world/WorldServer"))for(MethodNode m:c.methods){
   for(AbstractInsnNode a:m.instructions.toArray())if(a instanceof MethodInsnNode call){
    if(m.name.equals("<init>")&&call.owner.equals("java/util/TreeSet")&&call.name.equals("<init>")&&call.desc.equals("()V")){
     AbstractInsnNode next=call.getNext();while(next!=null&&next.getOpcode()<0)next=next.getNext();if(!(next instanceof FieldInsnNode field)||!field.name.equals("field_73065_O"))continue;
     AbstractInsnNode prior=call.getPrevious();while(prior!=null&&!(prior instanceof TypeInsnNode)){prior=prior.getPrevious();}
     if(!(prior instanceof TypeInsnNode allocation)||allocation.getOpcode()!=Opcodes.NEW||!allocation.desc.equals("java/util/TreeSet"))throw new IllegalStateException("Scheduled set constructor changed");
     allocation.desc="org/ps4java/legacy/LegacyTickIndex";call.owner="org/ps4java/legacy/LegacyTickIndex";index++;
    }
    if(m.name.equals("func_175712_a")&&call.owner.equals("java/util/TreeSet")&&call.name.equals("iterator")){
     m.instructions.insertBefore(call,new VarInsnNode(Opcodes.ALOAD,1));m.instructions.set(call,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyTickIndex","query","(Ljava/util/TreeSet;Ljava/lang/Object;)Ljava/util/Iterator;",false));query++;
    }
    if(m.name.equals("func_147456_g")&&call.owner.equals("java/util/Iterator")&&call.name.equals("hasNext")){
     InsnList x=new InsnList();x.add(new VarInsnNode(Opcodes.ALOAD,0));x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyForgeShutdown","worldCheckpoint","(Ljava/lang/Object;)Z",false));x.add(new InsnNode(Opcodes.ICONST_1));x.add(new InsnNode(Opcodes.IXOR));x.add(new InsnNode(Opcodes.IAND));m.instructions.insert(call,x);checkpoint++;
    }
   }
  }
  if(type.equals("net/minecraft/world/chunk/Chunk"))for(MethodNode m:c.methods)if(m.name.equals("func_150811_f")&&m.desc.equals("(II)Z")){
   LabelNode keep=new LabelNode();InsnList x=new InsnList();x.add(new VarInsnNode(Opcodes.ALOAD,0));x.add(new FieldInsnNode(Opcodes.GETFIELD,type,"field_76637_e","Lnet/minecraft/world/World;"));x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyForgeShutdown","worldCheckpoint","(Ljava/lang/Object;)Z",false));x.add(new JumpInsnNode(Opcodes.IFEQ,keep));x.add(new InsnNode(Opcodes.ICONST_0));x.add(new InsnNode(Opcodes.IRETURN));x.add(keep);x.add(new FrameNode(Opcodes.F_SAME,0,null,0,null));m.instructions.insert(x);checkpoint++;
  }
  if(type.equals("net/minecraft/world/WorldServer")&&(index!=1||query!=1||checkpoint!=2))throw new IllegalStateException("World server work bindings changed "+index+"/"+query+"/"+checkpoint);
  if(type.equals("net/minecraft/world/chunk/Chunk")&&checkpoint!=1)throw new IllegalStateException("Lighting boundary binding changed");
  ClassWriter first=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(first);ClassReader reader=new ClassReader(first.toByteArray());ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);
  reader.accept(new ClassVisitor(Opcodes.ASM9,w){public MethodVisitor visitMethod(int a,String n,String d,String s,String[] e){MethodVisitor v=super.visitMethod(a,n,d,s,e);int stage=
   type.equals("net/minecraft/world/WorldServer")?(n.equals("func_72835_b")?0:n.equals("func_175712_a")?6:-1):
   type.equals("net/minecraft/world/gen/ChunkProviderGenerate")?(n.equals("func_73154_d")?1:n.equals("func_73153_a")?2:n.equals("func_180518_a")?7:-1):
   type.equals("net/minecraft/world/chunk/Chunk")&&n.equals("func_150811_f")?3:
   type.equals("net/minecraft/world/gen/ChunkProviderServer")&&n.equals("loadChunk")?4:
   type.equals("net/minecraft/world/chunk/storage/AnvilChunkLoader")&&n.equals("func_75816_a")?5:-1;
   if(stage<0)return v;return new AdviceAdapter(Opcodes.ASM9,v,a,n,d){int start;protected void onMethodEnter(){invokeStatic(Type.getObjectType("org/ps4java/legacy/LegacyServerWork"),new org.objectweb.asm.commons.Method("begin","()J"));start=newLocal(Type.LONG_TYPE);storeLocal(start);}protected void onMethodExit(int op){if(op==ATHROW)return;push(stage);loadLocal(start);invokeStatic(Type.getObjectType("org/ps4java/legacy/LegacyServerWork"),new org.objectweb.asm.commons.Method("end","(IJ)V"));}};
  }},ClassReader.EXPAND_FRAMES);
  System.out.println("LEGACY189_SERVER_PATCH class="+type+" stopBoundaries="+checkpoint+" tickIndex="+index+" timing=true");return w.toByteArray();
 }
}
