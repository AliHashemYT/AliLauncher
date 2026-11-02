package org.ps4java.launch;

import java.security.*;
import java.util.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Exact original bytes only. Keep upstream jars, public method names and Mixin targets. */
public final class GraphicsPatches {
 private static final String BRIDGE="org/ps4java/launch/FramebufferGuard$Target";
 public static String expected(String owner){return GraphicsHashes.VALUES.get(owner.replace('/','.'));}
 public static byte[] transform(String name,byte[] original,byte[] current){
  String expected=expected(name);if(expected==null)return current;
  try{
   if(!expected.equals(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(original)))){
    System.err.println("ORBIS_GRAPHICS_PATCH skipped=unknown-bytes class="+name);return current;
   }
   ClassNode node=new ClassNode(Opcodes.ASM8);new ClassReader(current).accept(node,ClassReader.EXPAND_FRAMES);
   int changed=0;
   if(name.equals("egv")||name.equals("net.minecraft.class_276")){framebuffer(node,name.equals("egv"));changed=1;}
   else if(name.equals("fabric.net.raphimc.immediatelyfast.ImmediatelyFast")){
    for(MethodNode m:node.methods)if(m.name.equals("windowInit")&&m.desc.equals("()V"))for(AbstractInsnNode i:m.instructions.toArray())if(i instanceof FieldInsnNode f&&f.getOpcode()==Opcodes.GETFIELD&&f.owner.equals("fabric/net/raphimc/immediatelyfast/feature/core/ImmediatelyFastConfig")&&f.name.equals("fast_buffer_upload_size_mb")&&f.desc.equals("J")){
     m.instructions.insert(i,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/UploadRingPolicy","mebibytes","(J)J",false));changed++;
    }
   }
   else if(name.equals("me.ramidzkh.fabrishot.capture.CaptureTask")){
    int calls=0;
    for(MethodNode m:node.methods)if(m.name.equals("onRenderTick")&&m.desc.equals("()Z"))for(AbstractInsnNode i:m.instructions.toArray())if(i instanceof MethodInsnNode call&&call.owner.equals("me/ramidzkh/fabrishot/MinecraftInterface")&&call.name.equals("resize")&&call.desc.equals("(II)V")){
     if(calls++==0){m.instructions.insertBefore(i,new LdcInsnNode(Type.getObjectType(node.name)));m.instructions.set(i,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/ScreenshotPolicy","resize","(IILjava/lang/Class;)V",false));changed++;}
    }
    if(calls!=3)throw new SecurityException("Unknown pinned Fabrishot resize contract");
   }
   else for(MethodNode m:node.methods){
    if(name.endsWith("RenderRegion$RenderRegionArenas")&&m.name.equals("<init>")){
     for(AbstractInsnNode i:m.instructions)if(i instanceof LdcInsnNode l&&l.cst.equals(193536)){l.cst=48384;changed++;}
    }
    if(name.endsWith("AsyncBufferArena")){
     if(m.name.equals("ensureCapacity")&&m.desc.equals("(Lme/jellysquid/mods/sodium/client/gl/device/CommandList;I)V")){
      clear(m);m.instructions.add(new VarInsnNode(Opcodes.ALOAD,0));m.instructions.add(new VarInsnNode(Opcodes.ALOAD,1));m.instructions.add(new VarInsnNode(Opcodes.ILOAD,2));m.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/SodiumArena","ensureCapacity","(Ljava/lang/Object;Ljava/lang/Object;I)V",false));m.instructions.add(new InsnNode(Opcodes.RETURN));changed++;
     }
     if(m.name.equals("<init>")){
      for(AbstractInsnNode i:m.instructions.toArray())if(i instanceof IntInsnNode v&&v.operand==16&&i.getNext().getOpcode()==Opcodes.IDIV){v.operand=4;changed++;}
      for(AbstractInsnNode i:m.instructions.toArray())if(i.getOpcode()==Opcodes.RETURN){InsnList hook=new InsnList();hook.add(new VarInsnNode(Opcodes.ALOAD,0));hook.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/SodiumArena","register","(Ljava/lang/Object;)V",false));m.instructions.insertBefore(i,hook);}
     }
     if(m.name.equals("resize")&&m.desc.equals("(Lme/jellysquid/mods/sodium/client/gl/device/CommandList;I)V")){
      clear(m);m.instructions.add(new VarInsnNode(Opcodes.ALOAD,0));m.instructions.add(new VarInsnNode(Opcodes.ALOAD,1));m.instructions.add(new VarInsnNode(Opcodes.ILOAD,2));m.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/SodiumArena","resize","(Ljava/lang/Object;Ljava/lang/Object;I)V",false));m.instructions.add(new InsnNode(Opcodes.RETURN));changed++;
     }
    }
    if(name.endsWith("GLRenderDevice$ImmediateCommandList")&&(m.name.equals("allocateStorage")||m.name.equals("uploadData"))){
     for(AbstractInsnNode i:m.instructions.toArray())if(i instanceof MethodInsnNode call&&call.owner.equals("org/lwjgl/opengl/GL20C")&&call.name.equals("glBufferData")&&(call.desc.equals("(IJI)V")||call.desc.equals("(ILjava/nio/ByteBuffer;I)V"))){
      m.instructions.set(call,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/GpuStorage",m.name.equals("allocateStorage")?"allocate":"upload",call.desc,false));changed++;
     }
    }
   }
   int required=name.endsWith("AsyncBufferArena")?3:name.endsWith("GLRenderDevice$ImmediateCommandList")?2:1;if(changed!=required)throw new SecurityException("Unknown pinned graphics shape: "+name+" "+changed);
   ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);node.accept(writer);
   System.out.println("ORBIS_GRAPHICS_PATCH class="+name+" changes="+changed+" upstreamJarUnchanged=true heapAndDistanceUnchanged=true");return writer.toByteArray();
  }catch(NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}
 }
 private static void clear(MethodNode m){m.instructions.clear();m.tryCatchBlocks.clear();if(m.localVariables!=null)m.localVariables.clear();m.visibleLocalVariableAnnotations=null;m.invisibleLocalVariableAnnotations=null;}
 private static MethodNode bridge(ClassNode c,String name,String desc){MethodNode m=new MethodNode(Opcodes.ASM8,Opcodes.ACC_PUBLIC|Opcodes.ACC_SYNTHETIC,name,desc,null,null);c.methods.add(m);return m;}
 private static void framebuffer(ClassNode c,boolean vanilla){
  String[] fields=vanilla?new String[]{"c","d","e","f","h","i","j","k"}:new String[]{"field_1482","field_1481","field_1480","field_1477","field_1476","field_1475","field_1474","field_1483"};
  String resize=vanilla?"d":"method_22596",create=vanilla?"b":"method_1231",delete=vanilla?"a":"method_1238";
  for(String n:fields)if(c.fields.stream().noneMatch(f->f.name.equals(n)&&f.desc.equals("I")))throw new SecurityException("Unknown target state");
  MethodNode body=c.methods.stream().filter(m->m.name.equals(resize)&&m.desc.equals("(IIZ)V")).findFirst().orElseThrow();
  long shape=body.instructions.iterator().hasNext()?1:0;if(shape!=1)throw new SecurityException("Missing resize body");
  clear(body);body.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"com/mojang/blaze3d/systems/RenderSystem","assertOnRenderThreadOrInit","()V",false));
  body.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"com/mojang/blaze3d/platform/GlStateManager","_enableDepthTest","()V",false));
  body.instructions.add(new VarInsnNode(Opcodes.ALOAD,0));body.instructions.add(new VarInsnNode(Opcodes.ILOAD,1));body.instructions.add(new VarInsnNode(Opcodes.ILOAD,2));body.instructions.add(new VarInsnNode(Opcodes.ILOAD,3));
  body.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/FramebufferGuard","resize","(L"+BRIDGE+";IIZ)V",false));body.instructions.add(new InsnNode(Opcodes.RETURN));
  if(c.interfaces.contains(BRIDGE))throw new SecurityException("Target bridge already present");c.interfaces.add(BRIDGE);
  MethodNode state=bridge(c,"orbiscraft$state","()[I");state.instructions.add(new IntInsnNode(Opcodes.BIPUSH,8));state.instructions.add(new IntInsnNode(Opcodes.NEWARRAY,Opcodes.T_INT));
  for(int i=0;i<fields.length;i++){state.instructions.add(new InsnNode(Opcodes.DUP));state.instructions.add(new IntInsnNode(Opcodes.BIPUSH,i));state.instructions.add(new VarInsnNode(Opcodes.ALOAD,0));state.instructions.add(new FieldInsnNode(Opcodes.GETFIELD,c.name,fields[i],"I"));state.instructions.add(new InsnNode(Opcodes.IASTORE));}state.instructions.add(new InsnNode(Opcodes.ARETURN));
  MethodNode restore=bridge(c,"orbiscraft$state","([I)V");for(int i=0;i<fields.length;i++){restore.instructions.add(new VarInsnNode(Opcodes.ALOAD,0));restore.instructions.add(new VarInsnNode(Opcodes.ALOAD,1));restore.instructions.add(new IntInsnNode(Opcodes.BIPUSH,i));restore.instructions.add(new InsnNode(Opcodes.IALOAD));restore.instructions.add(new FieldInsnNode(Opcodes.PUTFIELD,c.name,fields[i],"I"));}restore.instructions.add(new InsnNode(Opcodes.RETURN));
  MethodNode alloc=bridge(c,"orbiscraft$create","(IIZ)V");alloc.instructions.add(new VarInsnNode(Opcodes.ALOAD,0));alloc.instructions.add(new VarInsnNode(Opcodes.ILOAD,1));alloc.instructions.add(new VarInsnNode(Opcodes.ILOAD,2));alloc.instructions.add(new VarInsnNode(Opcodes.ILOAD,3));alloc.instructions.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL,c.name,create,"(IIZ)V",false));alloc.instructions.add(new InsnNode(Opcodes.RETURN));
  MethodNode free=bridge(c,"orbiscraft$delete","()V");free.instructions.add(new VarInsnNode(Opcodes.ALOAD,0));free.instructions.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL,c.name,delete,"()V",false));free.instructions.add(new InsnNode(Opcodes.RETURN));
  MethodNode unbind=bridge(c,"orbiscraft$unbind","()V");unbind.instructions.add(new LdcInsnNode(36160));unbind.instructions.add(new InsnNode(Opcodes.ICONST_0));unbind.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"com/mojang/blaze3d/platform/GlStateManager","_glBindFramebuffer","(II)V",false));unbind.instructions.add(new InsnNode(Opcodes.RETURN));
 }
}
