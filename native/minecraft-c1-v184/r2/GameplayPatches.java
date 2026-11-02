package org.ps4java.launch;
import java.io.PrintStream;
import java.lang.reflect.Method;
import java.util.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Narrow compatibility/performance patches; never changes terrain math or saved NBT. */
public final class GameplayPatches {
    private static final Map<String,String> HASHES=new HashMap<>();
    static {
        HASHES.put("fkq$d","bc1462f3782b18d199aedac9527fc8d0f6f654d2ea1fe2919f7d0c92cddc7a27");
        HASHES.put("fmp","f9820f8e4599febea56bf3aed989d77e8490df624d40f8d71a0e800827069e67");
        HASHES.put("eim","adab707706a714f9fe52afbaff9ffff586eabd8a25763dc30deb8b6b029b9ada");
        HASHES.put("dcb","a5545f628865abec973631199c6f9ddcbdfdb68999ab2b4b51f4dfdea7ff33b0");
        HASHES.put("enq$a","62c86760e3e0b46b29dc91cc3967f6c4e197819c12bb9f749a70a33a7ba7f773");
        HASHES.put("enn","5f28dc1202de488010c9603a8fa88f7ab7c6bd8d180b8c2da7f8e64c51bcb078");
    }
    private static volatile boolean graphicsNotice;
    private static long nextReport;
    private static Method cacheSnapshot;
    public static Object graphicsValues(Object raw){
        if(!Boolean.parseBoolean(System.getProperty("ps4java.ps4.graphics.policy","true"))||!(raw instanceof List<?>))return raw;
        List<?> values=(List<?>)raw;boolean found=false;
        for(Object value:values)if(value instanceof Enum<?> && ((Enum<?>)value).getDeclaringClass().getName().equals("eng")&&((Enum<?>)value).ordinal()==2)found=true;
        if(!found)return raw;
        List<Object> safe=new ArrayList<>();for(Object value:values)if(!(value instanceof Enum<?>)||!((Enum<?>)value).getDeclaringClass().getName().equals("eng")||((Enum<?>)value).ordinal()!=2)safe.add(value);
        if(!graphicsNotice){graphicsNotice=true;System.out.println("PS4_GRAPHICS_POLICY Fabulous disabled after measured1080p transparency-target allocation failure; Fast/Fancy and1080p retained");}
        return List.copyOf(safe);
    }
    public static void report(ClassLoader loader,PrintStream out,long now){
        if(now<nextReport)return;nextReport=now+10_000_000_000L;
        MeshLightCache.report(out);ChunkPipeline.report(out,(now-ChunkPipeline.originNs)/1000000L);
        try{Method m=cacheSnapshot;if(m==null)cacheSnapshot=m=Class.forName("org.ps4java.game.PaletteCodecCache",false,loader).getMethod("snapshot");out.println("PALETTE_CACHE_METRIC "+m.invoke(null));}
        catch(ReflectiveOperationException missing){out.println("PALETTE_CACHE_METRIC {\"available\":false}");}
    }
    public static boolean planned(String name){return HASHES.containsKey(name);}
    public static String expectedHash(String name){return HASHES.get(name);}
    public static byte[] patch(String owner,byte[] bytes){
        if(!planned(owner))return bytes;
        if(owner.equals("fkq$d"))return MeshPatches.patch(bytes);
        if(owner.equals("fmp")||owner.equals("eim"))return PipelinePatches.patch(owner,bytes);
        ClassNode c=new ClassNode(Opcodes.ASM8);new ClassReader(bytes).accept(c,0);int changes=0;
        if(owner.equals("dcb")){
            for(MethodNode m:c.methods)if(m.name.equals("<clinit>"))for(AbstractInsnNode n:m.instructions.toArray())if(n instanceof FieldInsnNode){FieldInsnNode f=(FieldInsnNode)n;
                if(f.getOpcode()==Opcodes.PUTSTATIC&&f.owner.equals("dcb")&&f.name.equals("b")&&f.desc.equals("Lcom/mojang/serialization/Codec;")){
                    m.instructions.insertBefore(n,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/game/PaletteCodecCache","wrap","(Lcom/mojang/serialization/Codec;)Lcom/mojang/serialization/Codec;",false));changes++;
                }
            }
        }else if(owner.equals("enq$a")){
            for(MethodNode m:c.methods)if(m.name.equals("<init>")&&m.desc.equals("(Ljava/util/List;Ljava/util/List;Ljava/util/function/BooleanSupplier;Lenq$d$a;Lcom/mojang/serialization/Codec;)V")){
                InsnList code=new InsnList();code.add(new VarInsnNode(Opcodes.ALOAD,1));code.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/GameplayPatches","graphicsValues","(Ljava/lang/Object;)Ljava/lang/Object;",false));code.add(new TypeInsnNode(Opcodes.CHECKCAST,"java/util/List"));code.add(new VarInsnNode(Opcodes.ASTORE,1));m.instructions.insert(code);changes++;
            }
        }else if(owner.equals("enn")){
            List<MethodNode> added=new ArrayList<>();
            for(MethodNode m:c.methods){
                if(m.name.equals("f")&&m.desc.equals("(Z)V")){added.add(frame(m));changes++;}
                if(m.name.equals("a")&&m.desc.equals("(Leuq;)V")){
                    for(AbstractInsnNode n:m.instructions.toArray())if(n instanceof FieldInsnNode){FieldInsnNode f=(FieldInsnNode)n;if(f.getOpcode()==Opcodes.PUTFIELD&&f.owner.equals("enn")&&f.name.equals("z")&&f.desc.equals("Leuq;"))m.instructions.insert(n,new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","assigned","()V",false));}
                    added.add(screen(m));changes++;
                }
            }
            c.methods.addAll(added);
        }
        if(changes!=(owner.equals("enn")?2:1))throw new SecurityException("Missing exact gameplay patch "+owner+": "+changes);
        ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);return w.toByteArray();
    }
    private static MethodNode frame(MethodNode body){
        String old=body.name;int access=body.access;body.name="orbiscraft$frame$f";body.access=(access&~(Opcodes.ACC_PUBLIC|Opcodes.ACC_PROTECTED))|Opcodes.ACC_PRIVATE|Opcodes.ACC_SYNTHETIC;
        MethodNode w=new MethodNode(Opcodes.ASM8,access,old,body.desc,body.signature,body.exceptions.toArray(new String[0]));w.visitCode();w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","frameStart","()V",false);
        Label start=new Label(),end=new Label(),handler=new Label();w.visitTryCatchBlock(start,end,handler,"java/lang/Throwable");w.visitLabel(start);w.visitVarInsn(Opcodes.ALOAD,0);w.visitVarInsn(Opcodes.ILOAD,1);w.visitMethodInsn(Opcodes.INVOKESPECIAL,"enn",body.name,body.desc,false);w.visitLabel(end);w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","frameStop","()V",false);w.visitInsn(Opcodes.RETURN);
        w.visitLabel(handler);w.visitFrame(Opcodes.F_FULL,2,new Object[]{"enn",Opcodes.INTEGER},1,new Object[]{"java/lang/Throwable"});w.visitVarInsn(Opcodes.ASTORE,2);w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","frameStop","()V",false);w.visitVarInsn(Opcodes.ALOAD,2);w.visitInsn(Opcodes.ATHROW);w.visitMaxs(0,0);w.visitEnd();return w;
    }
    private static MethodNode screen(MethodNode body){
        String old=body.name;int access=body.access;body.name="orbiscraft$screen$a";body.access=(access&~(Opcodes.ACC_PUBLIC|Opcodes.ACC_PROTECTED))|Opcodes.ACC_PRIVATE|Opcodes.ACC_SYNTHETIC;
        MethodNode w=new MethodNode(Opcodes.ASM8,access,old,body.desc,body.signature,body.exceptions.toArray(new String[0]));w.visitCode();w.visitVarInsn(Opcodes.ALOAD,1);w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","begin","(Ljava/lang/Object;)J",false);w.visitVarInsn(Opcodes.LSTORE,2);
        Label start=new Label(),end=new Label(),handler=new Label();w.visitTryCatchBlock(start,end,handler,"java/lang/Throwable");w.visitLabel(start);w.visitVarInsn(Opcodes.ALOAD,0);w.visitVarInsn(Opcodes.ALOAD,1);w.visitMethodInsn(Opcodes.INVOKESPECIAL,"enn",body.name,body.desc,false);w.visitLabel(end);w.visitVarInsn(Opcodes.LLOAD,2);w.visitInsn(Opcodes.ICONST_0);w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","end","(JZ)V",false);w.visitInsn(Opcodes.RETURN);
        w.visitLabel(handler);w.visitFrame(Opcodes.F_FULL,3,new Object[]{"enn","euq",Opcodes.LONG},1,new Object[]{"java/lang/Throwable"});w.visitVarInsn(Opcodes.ASTORE,4);w.visitVarInsn(Opcodes.LLOAD,2);w.visitInsn(Opcodes.ICONST_1);w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/TransitionHooks","end","(JZ)V",false);w.visitVarInsn(Opcodes.ALOAD,4);w.visitInsn(Opcodes.ATHROW);w.visitMaxs(0,0);w.visitEnd();return w;
    }
}
