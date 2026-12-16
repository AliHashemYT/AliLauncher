/* AliLauncher — created and maintained by AliHashemYT.
 * 2.64: one render pipeline compile at a time, so chunk generation can have more workers.
 *
 * 2.55 set max.bg.threads=1 because parallel pipeline compiles on the background workers
 * (shaderc GLSL->SPIR-V, then Mesa's vkCreateGraphicsPipelines) ran the console out of native
 * memory. In 26.4 the same pool generates and meshes chunks, so one worker made world creation
 * and exploring crawl. This keeps the 2.55 guarantee where it matters (every compile of
 * PipelineBuilder.compilePipeline(RenderPipeline,Subpass,ShaderSource), the one path to both
 * native compilers) by holding a class-wide lock, and lets Game263 raise max.bg.threads.
 *
 * The rewrite:
 *   public Pending compilePipeline(p,s,src)          -> calls ali$compileLocked(this,p,s,src)
 *   private static synchronized ali$compileLocked     -> calls ali$compileUnlocked
 *   private ali$compileUnlocked                        = the original body, unchanged
 * Shape-checked, not hash-pinned: no PipelineBuilder, no such method or any other shape installs nothing
 * and returns false (Game263 then keeps one worker). */
package org.alilauncher.port263;

import java.io.IOException;
import java.lang.classfile.*;
import java.lang.constant.ClassDesc;
import java.lang.constant.MethodTypeDesc;
import java.lang.invoke.MethodHandles;
import java.lang.reflect.AccessFlag;

public final class PipelineCompileLock {
    static final String PACKAGE = "com.mojang.blaze3d.pipeline.";
    static final String TARGET = PACKAGE + "PipelineBuilder";
    static final String ANCHOR = PACKAGE + "ShaderSource";
    static final String NAME = "compilePipeline";
    static final String DESCRIPTOR = "(Lcom/mojang/blaze3d/pipeline/RenderPipeline;"
        + "Lcom/mojang/renderpearl/api/pipeline/RenderPassLayout$Subpass;Lcom/mojang/blaze3d/pipeline/ShaderSource;)"
        + "Lcom/mojang/renderpearl/api/pipeline/CompiledRenderPipeline$Pending;";
    static final String LOCKED = "ali$compileLocked", UNLOCKED = "ali$compileUnlocked";
    private PipelineCompileLock() {}

    /** True when every pipeline compile now runs under the lock. 2.70: never throws; a class of another shape
     *  stays as it is, and the caller then keeps one worker (the 2.55 guarantee without the lock). */
    public static boolean install() {
        try { return installOrThrow(); }
        catch (Throwable failure) { System.out.println("ALI270 pipeline lock: not installed (" + failure + ")"); return false; }
    }

    private static boolean installOrThrow() throws Exception {
        ClassLoader loader = PipelineCompileLock.class.getClassLoader();
        byte[] original;
        try (var in = loader.getResourceAsStream(TARGET.replace('.', '/') + ".class")) {
            if (in == null) { System.out.println("ALI264 pipeline lock: no PipelineBuilder, not installed"); return false; }
            original = in.readAllBytes();
        }
        byte[] bytes = transform(original);
        if (bytes == null) { System.out.println("ALI264 pipeline lock: no compilePipeline of the known shape, not installed"); return false; }
        Class<?> anchor;
        try { anchor = Class.forName(ANCHOR, false, loader); }
        catch (ClassNotFoundException e) { System.out.println("ALI264 pipeline lock: package anchor missing, not installed"); return false; }
        var lookup = MethodHandles.privateLookupIn(anchor, MethodHandles.lookup());
        if (!lookup.defineClass(bytes).getName().equals(TARGET)) throw new IOException("Pipeline lock defined an unexpected class");
        System.out.println("ALI264 pipeline lock: pipeline compiles run one at a time");
        return true;
    }

    /** Returns the rewritten class, or null when there is no instance compilePipeline of the known descriptor. */
    static byte[] transform(byte[] original) throws IOException {
        var cf = ClassFile.of();
        ClassModel model = cf.parse(original);
        String internal = TARGET.replace('.', '/');
        if (!model.thisClass().asInternalName().equals(internal)) throw new IOException("Pipeline lock: unexpected class name");
        int found = 0;
        for (MethodModel m : model.methods()) {
            if (m.methodName().stringValue().startsWith("ali$")) throw new IOException("Pipeline lock: PipelineBuilder already rewritten");
            if (!m.methodName().equalsString(NAME) || !m.methodType().equalsString(DESCRIPTOR)) continue;
            found++;
            if (m.flags().has(AccessFlag.STATIC) || m.flags().has(AccessFlag.ABSTRACT) || m.flags().has(AccessFlag.SYNCHRONIZED)
                || m.flags().has(AccessFlag.NATIVE) || m.code().isEmpty())
                throw new IOException("Pipeline lock: compilePipeline changed shape; AliLauncher needs an update for this Minecraft version");
        }
        if (found == 0) return null;
        if (found != 1) throw new IOException("Pipeline lock: more than one compilePipeline of the known descriptor");
        if (model.flags().has(AccessFlag.INTERFACE)) throw new IOException("Pipeline lock: PipelineBuilder became an interface");

        ClassDesc self = ClassDesc.ofInternalName(internal);
        MethodTypeDesc instanceType = MethodTypeDesc.ofDescriptor(DESCRIPTOR);
        MethodTypeDesc lockedType = instanceType.insertParameterTypes(0, self);
        ClassTransform rewrite = (builder, element) -> {
            if (element instanceof MethodModel m && m.methodName().equalsString(NAME) && m.methodType().equalsString(DESCRIPTOR)) {
                int flags = m.flags().flagsMask();
                // The original body, now private and reached only through the lock.
                builder.withMethod(UNLOCKED, instanceType, (flags & ~(ClassFile.ACC_PUBLIC | ClassFile.ACC_PROTECTED)) | ClassFile.ACC_PRIVATE | ClassFile.ACC_SYNTHETIC, mb -> {
                    for (MethodElement me : m) if (!(me instanceof AccessFlags)) mb.with(me);  // keep the new flags
                });
                // Same name, descriptor and access as before: every caller (lambda, other classes) lands here.
                builder.withMethod(NAME, instanceType, flags, mb -> {
                    for (MethodElement me : m) if (!(me instanceof CodeModel) && !(me instanceof AccessFlags)) mb.with(me);
                    mb.withCode(c -> c.aload(0).aload(1).aload(2).aload(3).invokestatic(self, LOCKED, lockedType).areturn());
                });
            } else builder.with(element);
        };
        // The lock: a static synchronized method, so the monitor is PipelineBuilder.class itself.
        ClassTransform lock = ClassTransform.endHandler(b -> b.withMethod(LOCKED, lockedType,
            ClassFile.ACC_PRIVATE | ClassFile.ACC_STATIC | ClassFile.ACC_SYNCHRONIZED | ClassFile.ACC_SYNTHETIC,
            mb -> mb.withCode(c -> c.aload(0).aload(1).aload(2).aload(3).invokespecial(self, UNLOCKED, instanceType).areturn())));
        return cf.transformClass(model, rewrite.andThen(lock));
    }
}
