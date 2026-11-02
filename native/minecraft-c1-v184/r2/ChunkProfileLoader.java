package org.ps4java.launch;

import java.io.*;
import java.net.*;
import java.security.*;
import java.security.cert.Certificate;
import java.util.*;
import java.util.jar.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Opt-in timing-only wrappers around exact, verified original 1.20.1 method bodies. */
public final class ChunkProfileLoader extends URLClassLoader {
    static final class Plan {final int id,arg,worldArg;final String name,desc;Plan(int i,String n,String d,int a){this(i,n,d,a,-1);}Plan(int i,String n,String d,int a,int w){id=i;name=n;desc=d;arg=a;worldArg=w;}}
    private static final Map<String,Plan[]> PLANS=new HashMap<>();
    private static final Map<String,String> HASHES=new HashMap<>();
    static {
        HASHES.put("net/minecraft/server/MinecraftServer","2b0e7aa067f0f36762eebcd646ef7221cc17c7766ec55974011accba19ac2d26");
        PLANS.put("net/minecraft/server/MinecraftServer",new Plan[]{new Plan(0,"n_","()V",-1),new Plan(1,"a","(Laio;)V",-1),new Plan(2,"b","(Laio;)V",-1)});
        HASHES.put("ddy","a47c882f8061c90617d58dec70447c2c187506d8692b4049b46c47c1d82853ee");
        PLANS.put("ddy",new Plan[]{new Plan(3,"a","(Lhs;Lddz;Lcne;Lddx;Ldvu;)V",3,2),new Plan(4,"a","(Lcng;Lcne;Lddx;)V",2,1),new Plan(9,"a","(Lcng;Lddx;Lcne;)V",1,2)});
        HASHES.put("dhn","60bbe1feaf7ddfea5c61b110382c9f486547d29e319a198e635b9ead176bcde7");
        PLANS.put("dhn",new Plan[]{new Plan(5,"a","(Ldim;Ldhy;Lcne;Lddx;)V",3,2),new Plan(6,"a","(Ldim;Lcne;Ldhy;Lddx;II)Lddx;",3,1),new Plan(7,"a","(Lddx;Ldih;Ldhy;Lcne;Lcnm;Lhr;Ldim;)V",0,3),new Plan(8,"a","(Laim;JLdhy;Lcnm;Lcne;Lddx;Ldhg$a;)V",5,4)});
        HASHES.put("aii","ec5fd3ff13b03033abbe164e9561d0411e37e6d9601cd20e1f312da964bf1a12");
        PLANS.put("aii",new Plan[]{new Plan(10,"a","(Lddx;Z)Ljava/util/concurrent/CompletableFuture;",0),new Plan(11,"b","(Lddx;Z)Ljava/util/concurrent/CompletableFuture;",0),new Plan(12,"f","()V",-1)});
        HASHES.put("dey","59c4760dd7c137f1c06e02d2b18b74733e0ffcea86e5e540ba4a6b51de12b4b6");
        PLANS.put("dey",new Plan[]{new Plan(13,"a","(Laif;Lddx;)Lqr;",1,0),new Plan(14,"a","(Laif;Lbqz;Lclt;Lqr;)Ldes;",2,0)});
        HASHES.put("dfe","e7fffa7c058a1f4d65f8b2177b03e165670372a2f5512e5ef7e16028f5fa7904");
        PLANS.put("dfe",new Plan[]{new Plan(15,"a","(Lclt;)Lqr;",0)});
        HASHES.put("dfd","19c897aad80bc50dd48645b6ef853b2f45bbc513e334b82938022d2f5501a7ff");
        PLANS.put("dfd",new Plan[]{new Plan(16,"a","(Lclt;Ljava/nio/ByteBuffer;)V",0),new Plan(17,"a","()V",-1)});
        HASHES.put("dec","c1a81f70ad914b2f57e5dcaaea0ccf138cb9d7ca3b0403691572a2d373184cd2");
        PLANS.put("dec",new Plan[]{new Plan(18,"a","(Laif;Ldvu;Laii;Ljava/util/function/Function;Lddx;)Ljava/util/concurrent/CompletableFuture;",4,0),new Plan(19,"a","(Ljava/util/concurrent/Executor;Laif;Lddy;Ldvu;Laii;Ljava/util/function/Function;Ljava/util/List;)Ljava/util/concurrent/CompletableFuture;",6,1)});
    }
    static {
        HASHES.put("fmp$c$b","6ad022f53261ff0e69d1c89c75ca5aa09899bf00be6479c7eafbed267836c172");
        PLANS.put("fmp$c$b",new Plan[]{new Plan(20,"a","(Lfjk;)Ljava/util/concurrent/CompletableFuture;",-1),new Plan(21,"a","(FFFLfjk;)Lfmp$c$b$a;",-1)});
        HASHES.put("eim","adab707706a714f9fe52afbaff9ffff586eabd8a25763dc30deb8b6b029b9ada");
        PLANS.put("eim",new Plan[]{new Plan(22,"a","(Leie$b;)V",0)});
    }
    static {
        HASHES.put("ahr","57c43ba245052d54f2755dc7343eec6e7a4b7ba65ac60d431da8e5cee624da2d");PLANS.put("ahr",new Plan[]{new Plan(23,"a","(Lahp;Ldec;)Ljava/util/concurrent/CompletableFuture;",0),new Plan(24,"a","(Laig;Lorg/apache/commons/lang3/mutable/MutableObject;Ldei;)V",2)});
        HASHES.put("feu","5aee3cad54bf47f49284aefa97652ccad85e905e8810172724ee100412395022");PLANS.put("feu",new Plan[]{new Plan(25,"a","(IILsf;Lqr;Ljava/util/function/Consumer;)Ldei;",-2),new Plan(31,"d","(II)V",-2)});
        HASHES.put("fmp","f9820f8e4599febea56bf3aed989d77e8490df624d40f8d71a0e800827069e67");PLANS.put("fmp",new Plan[]{new Plan(26,"a","(Lfmp$c$a;)V",0)});
        HASHES.put("fmp$c","05f965cd003339fa2ae6d57f7e30bc0537a9d4a518f2ea62ae134bc2be5994c3");PLANS.put("fmp$c",new Plan[]{new Plan(28,"a","(Lfkf;)Leim;",-1)});
    }
    public static URLClassLoader create(URL[] urls,ClassLoader parent){return new ChunkProfileLoader(urls,parent);}
    private ChunkProfileLoader(URL[] urls,ClassLoader parent){super(urls,parent);}
    private static String hash(byte[] value){try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value));}catch(NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}}
    public static byte[] instrumentIfPlanned(String owner,byte[] original){Plan[] plans=Boolean.getBoolean("ps4java.chunk.profile")?PLANS.get(owner):null;if(plans==null&&!GameplayPatches.planned(owner))return null;String expected=HASHES.containsKey(owner)?HASHES.get(owner):GameplayPatches.expectedHash(owner);if(!hash(original).equals(expected))throw new SecurityException("Unknown profile input "+owner);return GameplayPatches.patch(owner,plans==null?original:instrument(original,owner,plans));}
    @Override protected Class<?> findClass(String name)throws ClassNotFoundException {
        String owner=name.replace('.','/');Plan[] plans=Boolean.getBoolean("ps4java.chunk.profile")?PLANS.get(owner):null;if(plans==null&&!GameplayPatches.planned(owner))return super.findClass(name);
        URL resource=findResource(owner+".class");if(resource==null)throw new ClassNotFoundException(name);
        try {
            URLConnection connection=resource.openConnection();connection.setUseCaches(false);
            if(!(connection instanceof JarURLConnection))throw new SecurityException("Profile input must be the original JAR");
            JarURLConnection jarConnection=(JarURLConnection)connection;
            byte[] original;Certificate[] certs;URL base=jarConnection.getJarFileURL();Manifest manifest;
            try(JarFile jar=jarConnection.getJarFile()){
                JarEntry entry=jar.getJarEntry(owner+".class");if(entry==null)throw new ClassNotFoundException(name);
                // Read to EOF through JarVerifier before accepting original signers.
                try(InputStream input=jar.getInputStream(entry)){original=input.readNBytes(2*1024*1024+1);}
                if(original.length>2*1024*1024||!hash(original).equals(HASHES.containsKey(owner)?HASHES.get(owner):GameplayPatches.expectedHash(owner)))throw new SecurityException("Unknown Minecraft class bytes: "+owner);
                certs=entry.getCertificates();manifest=jar.getManifest();
            }
            int dot=name.lastIndexOf('.');if(dot>0){String pkg=name.substring(0,dot);if(getDefinedPackage(pkg)==null){try{if(manifest==null)definePackage(pkg,null,null,null,null,null,null,null);else definePackage(pkg,manifest,base);}catch(IllegalArgumentException raced){if(getDefinedPackage(pkg)==null)throw raced;}}}
            byte[] transformed=plans==null?original:instrument(original,owner,plans);
            transformed=GameplayPatches.patch(owner,transformed);
            System.out.println("CHUNK_PROFILE_CLASS {\"class\":\""+owner+"\",\"originalSha256\":\""+hash(original)+"\",\"wrappers\":"+(plans==null?0:plans.length)+",\"jarVerificationRetained\":true,\"terrainMethodBodiesUnchanged\":true}");
            return defineClass(name,transformed,0,transformed.length,new CodeSource(base,certs));
        }catch(IOException error){throw new ClassNotFoundException(name,error);}
    }
    static byte[] instrument(byte[] original,String owner,Plan[] plans){
        ClassReader reader=new ClassReader(original);ClassNode node=new ClassNode(Opcodes.ASM8);reader.accept(node,0);
        if(!owner.equals(node.name))throw new SecurityException("Wrong class");
        for(Plan plan:plans){
            MethodNode body=null;for(MethodNode m:node.methods)if(m.name.equals(plan.name)&&m.desc.equals(plan.desc)){if(body!=null)throw new SecurityException("Duplicate method");body=m;}
            if(body==null||(body.access&(Opcodes.ACC_ABSTRACT|Opcodes.ACC_NATIVE))!=0||body.name.startsWith("<"))throw new SecurityException("Missing concrete profile method: "+owner+"."+plan.name+plan.desc);
            MethodNode wrapper=wrap(owner,body,plan);node.methods.add(wrapper);
        }
        ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);node.accept(writer);return writer.toByteArray();
    }
    private static void wPosition(MethodVisitor v,int[] slots){v.visitVarInsn(Opcodes.ILOAD,slots[0]);v.visitVarInsn(Opcodes.ILOAD,slots[1]);v.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/ChunkPipeline","position","(II)Ljava/lang/Object;",false);}
    private static void value(MethodVisitor v,Type t,int slot){v.visitVarInsn(t.getOpcode(Opcodes.ILOAD),slot);}
    private static Object frameType(Type t){switch(t.getSort()){case Type.BOOLEAN:case Type.BYTE:case Type.CHAR:case Type.SHORT:case Type.INT:return Opcodes.INTEGER;case Type.FLOAT:return Opcodes.FLOAT;case Type.LONG:return Opcodes.LONG;case Type.DOUBLE:return Opcodes.DOUBLE;case Type.ARRAY:return t.getDescriptor();default:return t.getInternalName();}}
    private static MethodNode wrap(String owner,MethodNode body,Plan plan){
        boolean isStatic=(body.access&Opcodes.ACC_STATIC)!=0;int originalAccess=body.access;
        String originalName=body.name,renamed="orbiscraft$profile$"+plan.id+"$"+originalName;
        MethodNode w=new MethodNode(Opcodes.ASM8,originalAccess,originalName,body.desc,body.signature,body.exceptions.toArray(new String[0]));
        w.visibleAnnotations=body.visibleAnnotations;w.invisibleAnnotations=body.invisibleAnnotations;w.visibleParameterAnnotations=body.visibleParameterAnnotations;w.invisibleParameterAnnotations=body.invisibleParameterAnnotations;w.parameters=body.parameters;
        body.name=renamed;body.access=Opcodes.ACC_PRIVATE|Opcodes.ACC_SYNTHETIC|(originalAccess&(Opcodes.ACC_STATIC|Opcodes.ACC_STRICT));
        body.visibleAnnotations=null;body.invisibleAnnotations=null;body.visibleParameterAnnotations=null;body.invisibleParameterAnnotations=null;
        Type[] arguments=Type.getArgumentTypes(w.desc);Type ret=Type.getReturnType(w.desc);int slot=isStatic?0:1;int[] slots=new int[arguments.length];List<Object> locals=new ArrayList<>();if(!isStatic)locals.add(owner);
        for(int i=0;i<arguments.length;i++){slots[i]=slot;slot+=arguments[i].getSize();locals.add(frameType(arguments[i]));}
        int token=slot,result=token+1,failure=result+Math.max(1,ret.getSize());locals.add("java/lang/Object");
        w.visitCode();w.visitLdcInsn(plan.id);if(isStatic)w.visitInsn(Opcodes.ACONST_NULL);else w.visitVarInsn(Opcodes.ALOAD,0);
        if(plan.arg==-2){wPosition(w,slots);}else if(plan.arg>=0&&plan.arg<arguments.length&&(arguments[plan.arg].getSort()==Type.OBJECT||arguments[plan.arg].getSort()==Type.ARRAY))w.visitVarInsn(Opcodes.ALOAD,slots[plan.arg]);else w.visitInsn(Opcodes.ACONST_NULL);
        if(plan.worldArg>=0)w.visitVarInsn(Opcodes.ALOAD,slots[plan.worldArg]);else w.visitInsn(Opcodes.ACONST_NULL);
        w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/ChunkTimings","enter","(ILjava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;",false);w.visitVarInsn(Opcodes.ASTORE,token);
        Label start=new Label(),end=new Label(),handler=new Label();w.visitTryCatchBlock(start,end,handler,"java/lang/Throwable");w.visitLabel(start);
        if(!isStatic)w.visitVarInsn(Opcodes.ALOAD,0);for(int i=0;i<arguments.length;i++)value(w,arguments[i],slots[i]);
        w.visitMethodInsn(isStatic?Opcodes.INVOKESTATIC:Opcodes.INVOKESPECIAL,owner,renamed,w.desc,false);
        if(ret.getSort()!=Type.VOID)w.visitVarInsn(ret.getOpcode(Opcodes.ISTORE),result);w.visitLabel(end);
        w.visitVarInsn(Opcodes.ALOAD,token);if(ret.getSort()==Type.OBJECT||ret.getSort()==Type.ARRAY)w.visitVarInsn(Opcodes.ALOAD,result);else w.visitInsn(Opcodes.ACONST_NULL);w.visitInsn(Opcodes.ACONST_NULL);
        w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/ChunkTimings","exit","(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Throwable;)V",false);
        if(ret.getSort()!=Type.VOID)value(w,ret,result);w.visitInsn(ret.getOpcode(Opcodes.IRETURN));
        w.visitLabel(handler);w.visitFrame(Opcodes.F_FULL,locals.size(),locals.toArray(),1,new Object[]{"java/lang/Throwable"});w.visitVarInsn(Opcodes.ASTORE,failure);w.visitVarInsn(Opcodes.ALOAD,token);w.visitInsn(Opcodes.ACONST_NULL);w.visitVarInsn(Opcodes.ALOAD,failure);
        w.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/launch/ChunkTimings","exit","(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Throwable;)V",false);w.visitVarInsn(Opcodes.ALOAD,failure);w.visitInsn(Opcodes.ATHROW);w.visitMaxs(0,0);w.visitEnd();return w;
    }
}
