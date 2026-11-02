package org.ps4java.legacy;



import java.security.MessageDigest;

import java.util.HexFormat;

import org.objectweb.asm.*;

import org.objectweb.asm.commons.AdviceAdapter;



/** Narrow original-class binding. No terrain algorithm, save format or modern client change. */

public final class LegacyRepairs {

    private LegacyRepairs() {}

    public static byte[] transform(byte[] bytes) {

        ClassReader reader=new ClassReader(bytes);

        String type=reader.getClassName();
        if(type.equals("ave$16")&&!Boolean.getBoolean("ps4java.legacy.optifine"))return bytes;

        String expected=switch(type){case "ave$16"->"d3402060dd08daa42fa3a509d464ade33c114238cce4a6692ee60ea92978f7f1";case "bpo"->"6457699600875b212950be9a440382648cfd447e3a6d35b6e83178125dce42d9";case "ave"->"430a17aa1911bcd0251aa4dcecb013b6c5b251bb5d0122c7305de0e36dc33e82";case "bho"->"55eb083cdc50f2f1794f8b7cd22ae677d3bdb62499f941adfbfed49cab378b31";case "bhp"->"aeac84c13c6e0c240158ce507f8dbb84a008c46b05da1c1d786b9403de3fd967";default->null;};

        if(expected==null)return bytes;

        try {

            String hash=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));

            boolean reviewedOptiFine=Boolean.getBoolean("ps4java.legacy.optifine")&&((type.equals("bpo")&&hash.equals("869d345907c9e49396f1214dcfe52f14509106b7f04fa80367cbc74914e10cbc"))||(type.equals("bho")&&hash.equals("381976963d303e09ea0fba4fe4c0b0ec6db24db0b4da10e88fce999904e372c7")));
            if(!hash.equals(expected)&&!reviewedOptiFine)throw new IllegalStateException("Unreviewed legacy integrated-server class");

        }catch(java.security.NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}

        ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);int[] replacements={0},failureHooks={0},glGuards={0};

        reader.accept(new ClassVisitor(Opcodes.ASM9,writer){

            public MethodVisitor visitMethod(int access,String name,String descriptor,String signature,String[] exceptions){

                MethodVisitor next=super.visitMethod(access,name,descriptor,signature,exceptions);

                if(Boolean.getBoolean("ps4java.legacy.optifine")&&((type.equals("ave")&&name.equals("a")&&descriptor.equals("()V"))||type.equals("ave$16")))return new MethodVisitor(Opcodes.ASM9,next){
                 public void visitMethodInsn(int op,String owner,String method,String desc,boolean iface){
                  if(type.equals("ave")&&op==Opcodes.INVOKESTATIC&&owner.equals("b")&&method.equals("a")&&desc.equals("(Ljava/lang/Throwable;Ljava/lang/String;)Lb;")){super.visitInsn(Opcodes.DUP2);super.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyFailureDiagnostics","record","(Ljava/lang/Throwable;Ljava/lang/String;)V",false);failureHooks[0]++;}
                  if(type.equals("ave$16")&&op==Opcodes.INVOKESTATIC&&owner.equals("org/lwjgl/opengl/GL11")&&method.equals("glGetString")&&desc.equals("(I)Ljava/lang/String;")){super.visitMethodInsn(op,"org/ps4java/legacy/LegacyFailureDiagnostics","glString",desc,false);glGuards[0]++;}else super.visitMethodInsn(op,owner,method,desc,iface);
                 }
                };
                if(!type.equals("bpo")) {

                    int metric=type.equals("bhp")&&name.equals("a")&&descriptor.equals("(Lbhn;)V")?0:type.equals("bho")&&name.equals("a")&&descriptor.equals("(Lbfd;ILbht;)V")?1:type.equals("bho")&&name.equals("a")&&descriptor.equals("(Lbfd;Lbmt;)V")?2:type.equals("bho")&&name.equals("a")&&descriptor.equals("(Ladf;Lbfd;Lbht;Lbhq;)Lcom/google/common/util/concurrent/ListenableFuture;")?3:-1;

                    boolean frame=type.equals("ave")&&name.equals("av")&&descriptor.equals("()V"),screen=type.equals("ave")&&name.equals("a")&&descriptor.equals("(Laxu;)V"),world=type.equals("ave")&&name.equals("a")&&descriptor.equals("(Lbdb;Ljava/lang/String;)V");

                    if(metric<0&&!frame&&!screen&&!world)return next;

                    return new AdviceAdapter(Opcodes.ASM9,next,access,name,descriptor){int start;

                        protected void onMethodEnter(){if(frame){loadThis();invokeStatic(Type.getObjectType("org/ps4java/legacy/LegacyResolution"),new org.objectweb.asm.commons.Method("frame","(Ljava/lang/Object;)V"));}invokeStatic(Type.getObjectType("org/ps4java/legacy/LegacyTrace"),new org.objectweb.asm.commons.Method("begin","()J"));start=newLocal(Type.LONG_TYPE);storeLocal(start);if(world)world(false);}

                        void world(boolean end){loadArg(0);push(end);loadLocal(start);invokeStatic(Type.getObjectType("org/ps4java/legacy/LegacyTrace"),new org.objectweb.asm.commons.Method("world","(Ljava/lang/Object;ZJ)V"));}

                        protected void onMethodExit(int op){if(op==ATHROW)return;if(world)world(true);else if(screen){loadArg(0);loadLocal(start);invokeStatic(Type.getObjectType("org/ps4java/legacy/LegacyTrace"),new org.objectweb.asm.commons.Method("screen","(Ljava/lang/Object;J)V"));}else{if(!frame)push(metric);loadLocal(start);invokeStatic(Type.getObjectType("org/ps4java/legacy/LegacyTrace"),new org.objectweb.asm.commons.Method(frame?"frame":"end",frame?"(J)V":"(IJ)V"));}}

                    };

                }

                if(!name.equals("w")||!descriptor.equals("()V"))return next;

                return new MethodVisitor(Opcodes.ASM9,next){

                    public void visitMethodInsn(int opcode,String owner,String method,String desc,boolean iface){

                        if(opcode==Opcodes.INVOKESTATIC&&owner.equals("com/google/common/util/concurrent/Futures")&&method.equals("getUnchecked")&&desc.equals("(Ljava/util/concurrent/Future;)Ljava/lang/Object;")){

                            super.visitVarInsn(Opcodes.ALOAD,0);

                            super.visitMethodInsn(Opcodes.INVOKESTATIC,"org/ps4java/legacy/LegacyShutdown","await","(Ljava/util/concurrent/Future;Ljava/lang/Object;)Ljava/lang/Object;",false);replacements[0]++;

                        }else super.visitMethodInsn(opcode,owner,method,desc,iface);

                    }

                };

            }

        },ClassReader.EXPAND_FRAMES);

        if(type.equals("bpo")&&replacements[0]!=1)throw new IllegalStateException("Legacy stop wait binding changed");

        if(Boolean.getBoolean("ps4java.legacy.optifine")&&((type.equals("ave")&&failureHooks[0]!=1)||(type.equals("ave$16")&&glGuards[0]!=3)))throw new IllegalStateException("Legacy failure-report binding changed");
        System.out.println("LEGACY189_REPAIR class="+type+" shutdownWaitGuards="+replacements[0]+" boundedTimingHooks=true");

        return writer.toByteArray();

    }

}

