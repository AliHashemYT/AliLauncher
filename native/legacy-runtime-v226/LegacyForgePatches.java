package org.ps4java.legacy;
import java.security.*;
import java.util.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
/** Forge-only Java17 compatibility. Original Vanilla repair hashes remain unchanged. */
public final class LegacyForgePatches {
 private LegacyForgePatches(){}
 public static byte[] afterOptiFine(byte[] bytes){
  ClassReader r=new ClassReader(bytes);String n=r.getClassName();if(!n.equals("net/minecraft/server/integrated/IntegratedServer")&&!n.equals("bpo"))return bytes;
  ClassNode c=new ClassNode(Opcodes.ASM9);r.accept(c,0);int count=0;
  for(MethodNode m:c.methods)if((m.name.equals("func_71263_m")||m.name.equals("w"))&&m.desc.equals("()V"))for(AbstractInsnNode a:m.instructions.toArray())
   if(a instanceof MethodInsnNode call&&call.getOpcode()==Opcodes.INVOKESTATIC&&call.owner.equals("com/google/common/util/concurrent/Futures")&&call.name.equals("getUnchecked")&&call.desc.equals("(Ljava/util/concurrent/Future;)Ljava/lang/Object;")){
    m.instructions.insertBefore(call,new VarInsnNode(Opcodes.ALOAD,0));m.instructions.set(call,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyForgeShutdown","await","(Ljava/util/concurrent/Future;Ljava/lang/Object;)Ljava/lang/Object;",false));count++;
   }
  if(count!=1)throw new IllegalStateException("Forge integrated-server stop wait binding changed");
  ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);return w.toByteArray();
 }
 private static void pinned(byte[] bytes,String expected){try{if(!HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)).equals(expected))throw new IllegalStateException("Unreviewed Forge reflection adapter class");}catch(NoSuchAlgorithmException e){throw new AssertionError(e);}}
 public static byte[] transform(String transformedName,byte[] bytes){
  ClassReader r=new ClassReader(bytes);ClassNode c=new ClassNode(Opcodes.ASM9);r.accept(c,0);boolean changed=false;
  if(c.name.equals("com/shiny/joypadmod/ControllerSettings")){
   // The actual 0.21 release differs from its later source branch: generic
   // joy.attack uses combined axis 4. Our Orbis facade has split LT=4 / RT=5.
   // Change only that default selector, before the genuine saved-binding load.
   pinned(bytes,"1edb407f7705bdb001ec0620f58054e8c660b00aa120d485110b8922f4840196");
   int count=0;for(MethodNode m:c.methods)if(m.name.equals("setDefaultJoyBindingMap")&&m.desc.equals("(IZ)V")){
    for(AbstractInsnNode n:m.instructions.toArray())if(n instanceof LdcInsnNode ldc&&"joy.attack".equals(ldc.cst)){
     AbstractInsnNode at=n.getPrevious();while(at!=null&&!(at instanceof VarInsnNode v&&v.getOpcode()==Opcodes.ISTORE&&v.var==6))at=at.getPrevious();
     if(at==null)continue;AbstractInsnNode value=at.getPrevious();while(value!=null&&value.getOpcode()<0)value=value.getPrevious();
     if(value!=null&&value.getOpcode()==Opcodes.ICONST_4){m.instructions.set(value,new InsnNode(Opcodes.ICONST_5));count++;}
    }
   }
   if(count!=1)throw new IllegalStateException("Joypad split-trigger default binding changed");changed=true;
  }
  if(c.name.equals("net/minecraftforge/fml/common/registry/ObjectHolderRef")){
   pinned(bytes,"a76ac992b239152dae38fdf695b978a2ef17517d9b5b19146483dcb41d1b8684");int count=0;
   for(MethodNode m:c.methods)if(m.name.equals("makeWritable")&&m.desc.equals("(Ljava/lang/reflect/Field;)V")){
    m.instructions.clear();m.tryCatchBlocks.clear();if(m.localVariables!=null)m.localVariables.clear();
    InsnList x=m.instructions;
    x.add(new VarInsnNode(Opcodes.ALOAD,0));x.add(new InsnNode(Opcodes.ICONST_0));x.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyForgeFields","accessor","(Ljava/lang/reflect/Field;Z)Ljava/lang/reflect/Field;",false));x.add(new InsnNode(Opcodes.POP));
    x.add(new LdcInsnNode(Type.getType("Lorg/ps4java/legacy/LegacyForgeFields;")));x.add(new LdcInsnNode("accessor"));x.add(new InsnNode(Opcodes.ICONST_2));x.add(new TypeInsnNode(Opcodes.ANEWARRAY,"java/lang/Class"));x.add(new InsnNode(Opcodes.DUP));x.add(new InsnNode(Opcodes.ICONST_0));x.add(new LdcInsnNode(Type.getType("Ljava/lang/reflect/Field;")));x.add(new InsnNode(Opcodes.AASTORE));x.add(new InsnNode(Opcodes.DUP));x.add(new InsnNode(Opcodes.ICONST_1));x.add(new FieldInsnNode(Opcodes.GETSTATIC,"java/lang/Boolean","TYPE","Ljava/lang/Class;"));x.add(new InsnNode(Opcodes.AASTORE));x.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL,"java/lang/Class","getMethod","(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;",false));x.add(new FieldInsnNode(Opcodes.PUTSTATIC,c.name,"newFieldAccessor","Ljava/lang/reflect/Method;"));
    x.add(new LdcInsnNode(Type.getType("Ljava/lang/reflect/Field;")));x.add(new LdcInsnNode("set"));x.add(new InsnNode(Opcodes.ICONST_2));x.add(new TypeInsnNode(Opcodes.ANEWARRAY,"java/lang/Class"));for(int i=0;i<2;i++){x.add(new InsnNode(Opcodes.DUP));x.add(new InsnNode(i==0?Opcodes.ICONST_0:Opcodes.ICONST_1));x.add(new LdcInsnNode(Type.getType("Ljava/lang/Object;")));x.add(new InsnNode(Opcodes.AASTORE));}x.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL,"java/lang/Class","getMethod","(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;",false));x.add(new FieldInsnNode(Opcodes.PUTSTATIC,c.name,"fieldAccessorSet","Ljava/lang/reflect/Method;"));x.add(new InsnNode(Opcodes.RETURN));m.maxStack=8;m.maxLocals=1;count++;
   }
   if(count!=1)throw new IllegalStateException("Forge holder adapter binding changed");changed=true;
  }
  if(c.name.equals("net/minecraftforge/fml/common/registry/ObjectHolderRegistry")){
   pinned(bytes,"789bc5b5e271e53a2a61acbc185e3b917d5572e11f133046b79381d6e893520f");
   int count=0;for(MethodNode m:c.methods)if(m.name.equals("scanClassForFields"))for(AbstractInsnNode a:m.instructions.toArray())if(a instanceof MethodInsnNode n&&n.owner.equals("java/lang/reflect/Field")&&n.name.equals("getModifiers")&&n.desc.equals("()I")){m.instructions.set(a,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyForgeFields","modifiers","(Ljava/lang/reflect/Field;)I",false));count++;}
   if(count!=1)throw new IllegalStateException("Forge holder scanner binding changed");changed=true;
  }
  if(c.name.equals("net/minecraftforge/common/util/EnumHelper")){
   pinned(bytes,"fbebdc80e8d1b1fe88c4c30cce471bb4a7b199a82e478d72813b78646f14901a");int count=0;
   for(MethodNode m:c.methods)if(m.name.equals("setFailsafeFieldValue")&&m.desc.equals("(Ljava/lang/reflect/Field;Ljava/lang/Object;Ljava/lang/Object;)V")){
    m.instructions.clear();m.tryCatchBlocks.clear();if(m.localVariables!=null)m.localVariables.clear();
    for(int i=0;i<3;i++)m.instructions.add(new VarInsnNode(Opcodes.ALOAD,i));
    m.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyForgeFields","setHolder",m.desc,false));m.instructions.add(new InsnNode(Opcodes.RETURN));m.maxStack=3;m.maxLocals=3;count++;
   }
   if(count!=1)throw new IllegalStateException("Forge capability holder binding changed");changed=true;
  }
  if(c.name.equals("net/minecraftforge/client/model/ModelLoader$White")){
   pinned(bytes,"ee8be939f5756b3da311b3aedc68974dd5971f8a5111af9cf22791573cc8270b");int count=0;
   for(MethodNode m:c.methods)if(m.name.equals("load"))for(AbstractInsnNode a:m.instructions.toArray())if(a instanceof MethodInsnNode n&&n.name.equals("createGraphics")){
    AbstractInsnNode begin=a.getPrevious(),end=a;int removed=0;
    while(!(end instanceof MethodInsnNode call&&call.name.equals("clearRect"))){end=end.getNext();if(end==null||++removed>16)throw new IllegalStateException("Forge white texture shape changed");}
    AbstractInsnNode stop=end.getNext();for(AbstractInsnNode cur=begin;cur!=stop;){AbstractInsnNode next=cur.getNext();m.instructions.remove(cur);cur=next;}
    InsnList fill=new InsnList();fill.add(new VarInsnNode(Opcodes.ALOAD,3));fill.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyForgeImages","white","(Lorg/ps4java/legacy/image/BufferedImage;)V",false));m.instructions.insertBefore(stop,fill);count++;
   }
   if(count!=1)throw new IllegalStateException("Forge white texture binding changed");changed=true;
  }
  String holder="Lnet/minecraftforge/fml/common/registry/GameRegistry$ObjectHolder;",stack="Lnet/minecraftforge/fml/common/registry/GameRegistry$ItemStackHolder;";
  boolean all=Set.of("net.minecraft.init.Blocks","net.minecraft.init.Items").contains(transformedName)||has(c.visibleAnnotations,holder)||has(c.visibleAnnotations,stack);
  for(FieldNode f:c.fields)if((all||has(f.visibleAnnotations,holder)||has(f.visibleAnnotations,stack)||has(f.visibleAnnotations,"Lnet/minecraftforge/common/capabilities/CapabilityInject;"))&&(f.access&(Opcodes.ACC_STATIC|Opcodes.ACC_FINAL))==(Opcodes.ACC_STATIC|Opcodes.ACC_FINAL)&&(f.desc.startsWith("L")||f.desc.startsWith("["))){f.access&=~Opcodes.ACC_FINAL;if(f.visibleAnnotations==null)f.visibleAnnotations=new ArrayList<>();f.visibleAnnotations.add(new AnnotationNode("Lorg/ps4java/legacy/WasFinalHolder;"));changed=true;}
  if(!changed)return bytes;ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);System.out.println("LEGACY189_FORGE_JAVA17 adapter="+c.name+" field_definition_before_initialization=true");return w.toByteArray();
 }
 private static boolean has(List<AnnotationNode> list,String name){if(list==null)return false;for(AnnotationNode n:list)if(n.desc.equals(name))return true;return false;}
}
