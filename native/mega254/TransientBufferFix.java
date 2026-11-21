/* AliLauncher â€” created and maintained by AliHashemYT. */
package org.alilauncher.port263;

import java.io.IOException;
import java.lang.classfile.*;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.constant.*;
import java.lang.invoke.MethodHandles;
import java.security.MessageDigest;
import java.util.HexFormat;

public final class TransientBufferFix {
    private static final String PREFIX = "com.mojang.renderpearl.backend.vulkan.";
    private static final String TARGET = PREFIX + "VulkanTransientMemory";
    private static final String SHA256 = "ca8c82dc7df8c31c82a94e7d0e18249c0e225848276ae900ca2f9ab5420a493b";
    private static final ClassDesc BLOCK = ClassDesc.of(TARGET + "$VulkanAllocation");
    private static final ClassDesc VMA = ClassDesc.of("org.lwjgl.util.vma.Vma");

    public static void install() throws Exception {
        var loader = TransientBufferFix.class.getClassLoader();
        Class<?> anchor = Class.forName(PREFIX + "Destroyable", false, loader);
        byte[] original;
        try (var in = anchor.getResourceAsStream("VulkanTransientMemory.class")) {
            if (in == null) throw new IOException("26.3 Vulkan transient allocator class missing");
            original = in.readAllBytes();
        }
        var bytes = transform(original);
        var lookup = MethodHandles.privateLookupIn(anchor, MethodHandles.lookup());
        if (!lookup.defineClass(bytes).getName().equals(TARGET))
            throw new IOException("Unexpected 26.3 allocator class");
        System.out.println("ALI254 transient Vulkan buffer lifecycle installed");
    }

    static byte[] transform(byte[] original) throws Exception {
        if (!SHA256.equals(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(original))))
            throw new IOException("Unsupported Vulkan transient allocator class revision");
        int[] sites = {0};
        var cf = ClassFile.of();
        var result = cf.transformClass(cf.parse(original), ClassTransform.transformingMethodBodies(
            method -> method.methodName().equalsString("freeVulkanBlock")
                && method.methodTypeSymbol().equals(MethodTypeDesc.of(ConstantDescs.CD_void, BLOCK)),
            (builder, element) -> {
                if (element instanceof InvokeInstruction call && call.opcode() == Opcode.INVOKESTATIC
                    && call.owner().asSymbol().equals(VMA) && call.name().equalsString("vmaDestroyBuffer")
                    && call.type().equalsString("(JJJ)V")) {
                    // The pinned allocator stores zero for an unmapped block and the
                    // successful explicit vmaMapMemory result for a mapped block.
                    // Run at the existing deferred-destruction point, after GPU use.
                    builder.aload(1).invokevirtual(BLOCK,"hostPtr",MethodTypeDesc.of(ConstantDescs.CD_long))
                        .invokestatic(ClassDesc.of(TransientBufferFix.class.getName()),"release",
                            MethodTypeDesc.ofDescriptor("(JJJJ)V"));
                    sites[0]++;
                } else builder.with(element);
            }));
        if (sites[0] != 1) throw new IOException("Expected one deferred transient buffer destruction site");
        return result;
    }

    public static void release(long allocator, long buffer, long allocation, long hostPointer) {
        if (hostPointer != 0) org.lwjgl.util.vma.Vma.vmaUnmapMemory(allocator, allocation);
        org.lwjgl.util.vma.Vma.vmaDestroyBuffer(allocator, buffer, allocation);
    }
}
