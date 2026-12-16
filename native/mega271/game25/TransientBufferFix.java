/* AliLauncher, created and maintained by AliHashemYT.
 * 2.71: the 2.54 transient Vulkan buffer fix, by shape instead of by one exact class hash.
 *
 * Minecraft's VulkanTransientMemory maps a block with vmaMapMemory and destroys it without unmapping it, so
 * native memory grows. freeVulkanBlock gets one unmap in front of its one vmaDestroyBuffer. 2.54 accepted only the
 * exact class of 26.3/26.4; 26.4.1-rc-3 changed another method of that class. Now the class fits when
 *   - it is that exact class (REVIEWED), or
 *   - freeVulkanBlock(VulkanAllocation)V is there once with one vmaDestroyBuffer(JJJ)V, the class maps with
 *     vmaMapMemory, nothing in it unmaps, and VulkanAllocation has hostPtr()J.
 * For 26.3 and 26.4 the result is byte-identical to the 2.54 one. Any other shape is left unchanged: the game runs,
 * without this fix (a long session may then use more memory). */
package org.alilauncher.port263;

import java.io.IOException;
import java.lang.classfile.*;
import java.lang.classfile.constantpool.MemberRefEntry;
import java.lang.classfile.constantpool.PoolEntry;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.constant.*;
import java.lang.invoke.MethodHandles;
import java.security.MessageDigest;
import java.util.HexFormat;

public final class TransientBufferFix {
    private static final String PREFIX = "com.mojang.renderpearl.backend.vulkan.";
    static final String TARGET = PREFIX + "VulkanTransientMemory", ALLOCATION = TARGET + "$VulkanAllocation";
    static final String REVIEWED = "ca8c82dc7df8c31c82a94e7d0e18249c0e225848276ae900ca2f9ab5420a493b";
    private static final ClassDesc BLOCK = ClassDesc.of(ALLOCATION);
    private static final ClassDesc VMA = ClassDesc.of("org.lwjgl.util.vma.Vma");
    private TransientBufferFix() {}

    /** Vanilla route. Never throws: without the fix the game still runs. */
    public static void install() {
        try { System.out.println("ALI271 transient buffers: " + installOrExplain()); }
        catch (Throwable failure) { System.out.println("ALI271 transient buffers: NOT applied (" + failure + ")"); }
    }

    static String installOrExplain() throws Exception {
        var loader = TransientBufferFix.class.getClassLoader();
        byte[] original = resource(TARGET);
        if (original == null) return "NOT applied (no " + TARGET + ")";
        byte[] bytes = transform(original);
        if (bytes == null) return "NOT applied (the class changed shape)";
        Class<?> anchor = Class.forName(PREFIX + "Destroyable", false, loader);
        var lookup = MethodHandles.privateLookupIn(anchor, MethodHandles.lookup());
        if (!lookup.defineClass(bytes).getName().equals(TARGET)) throw new IOException("defined an unexpected class");
        return "applied" + (reviewed(original) ? "" : " by shape");
    }

    static byte[] resource(String name) throws IOException {
        try (var in = TransientBufferFix.class.getClassLoader().getResourceAsStream(name.replace('.', '/') + ".class")) {
            return in == null ? null : in.readAllBytes();
        }
    }

    static boolean reviewed(byte[] original) throws Exception {
        return REVIEWED.equals(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(original)));
    }

    /** The rewritten class, or null when the shape does not fit. */
    static byte[] transform(byte[] original) throws Exception {
        return transform(original, reviewed(original) ? null : resource(ALLOCATION));
    }

    /** allocation: the bytes of VulkanAllocation; not looked at for the reviewed class. */
    static byte[] transform(byte[] original, byte[] allocation) throws Exception {
        var cf = ClassFile.of();
        ClassModel model = cf.parse(original);
        if (!reviewed(original) && !fits(model, allocation)) return null;
        int[] sites = {0};
        var result = cf.transformClass(model, ClassTransform.transformingMethodBodies(TransientBufferFix::target,
            (builder, element) -> {
                if (element instanceof InvokeInstruction call && destroys(call)) {
                    // hostPtr is zero for an unmapped block and the vmaMapMemory result for a mapped one.
                    // Runs at the existing deferred-destruction point, after GPU use.
                    builder.aload(1).invokevirtual(BLOCK,"hostPtr",MethodTypeDesc.of(ConstantDescs.CD_long))
                        .invokestatic(ClassDesc.of(TransientBufferFix.class.getName()),"release",
                            MethodTypeDesc.ofDescriptor("(JJJJ)V"));
                    sites[0]++;
                } else builder.with(element);
            }));
        if (sites[0] != 1) throw new IOException("Expected one deferred transient buffer destruction site");
        return result;
    }

    static boolean target(MethodModel method) {
        return method.methodName().equalsString("freeVulkanBlock")
            && method.methodTypeSymbol().equals(MethodTypeDesc.of(ConstantDescs.CD_void, BLOCK));
    }

    static boolean destroys(InvokeInstruction call) {
        return call.opcode() == Opcode.INVOKESTATIC && call.owner().asSymbol().equals(VMA)
            && call.name().equalsString("vmaDestroyBuffer") && call.type().equalsString("(JJJ)V");
    }

    static boolean fits(ClassModel model, byte[] allocation) {
        if (!model.thisClass().asInternalName().equals(TARGET.replace('.', '/')) || allocation == null) return false;
        int methods = 0, sites = 0;
        for (MethodModel m : model.methods()) if (target(m)) {
            methods++;
            // aload 1 must still be the block: an instance method that never stores into local 1.
            if (m.flags().has(java.lang.reflect.AccessFlag.STATIC) || m.code().isEmpty()) return false;
            for (CodeElement e : m.code().get()) {
                if (e instanceof InvokeInstruction call && destroys(call)) sites++;
                if (e instanceof java.lang.classfile.instruction.StoreInstruction store && store.slot() <= 1) return false;
            }
        }
        boolean maps = false;
        for (PoolEntry entry : model.constantPool()) if (entry instanceof MemberRefEntry ref && ref.owner().asInternalName().equals("org/lwjgl/util/vma/Vma")) {
            if (ref.name().equalsString("vmaMapMemory")) maps = true;
            if (ref.name().stringValue().contains("vmaUnmapMemory")) return false; // Minecraft does it itself now
        }
        if (methods != 1 || sites != 1 || !maps) return false;
        for (MethodModel m : ClassFile.of().parse(allocation).methods())
            if (m.methodName().equalsString("hostPtr") && m.methodType().equalsString("()J") && !m.flags().has(java.lang.reflect.AccessFlag.STATIC)
                && !m.flags().has(java.lang.reflect.AccessFlag.PRIVATE)) return true;
        return false;
    }

    public static void release(long allocator, long buffer, long allocation, long hostPointer) {
        if (hostPointer != 0) org.lwjgl.util.vma.Vma.vmaUnmapMemory(allocator, allocation);
        org.lwjgl.util.vma.Vma.vmaDestroyBuffer(allocator, buffer, allocation);
    }
}
