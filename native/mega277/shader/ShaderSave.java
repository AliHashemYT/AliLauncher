package ali277;

import java.lang.classfile.*;
import java.lang.constant.*;
import java.lang.foreign.*;
import java.lang.instrument.*;
import java.nio.file.*;
import java.security.*;
import java.util.HexFormat;

/** AliLauncher by AliHashemYT. PC test only: saves every SPIR-V module the game hands to Vulkan. */
public final class ShaderSave {
    static Path out;

    public static void premain(String folder, Instrumentation inst) throws Exception {
        out = Files.createDirectories(Path.of(folder));
        inst.addTransformer(new ClassFileTransformer() {
            @Override public byte[] transform(ClassLoader l, String name, Class<?> c, ProtectionDomain d, byte[] b) {
                try {
                    var cf = ClassFile.of();
                    // Iris writes other shaders for other makers of graphics cards: here it sees the PS4's.
                    if ("net/irisshaders/iris/gl/shader/StandardMacros".equals(name))
                        return cf.transformClass(cf.parse(b), answer("getVendor", "MC_GL_VENDOR_AMD").andThen(answer("getRenderer", "MC_GL_RENDERER_MESA")));
                    if (!"org/lwjgl/vulkan/VK10".equals(name)) return null;
                    return cf.transformClass(cf.parse(b), ClassTransform.transformingMethodBodies(
                        m -> m.methodName().equalsString("nvkCreateShaderModule"),
                        new CodeTransform() {
                            @Override public void atStart(CodeBuilder code) {
                                code.lload(1).invokestatic(ClassDesc.of("ali277.ShaderSave"), "save", MethodTypeDesc.ofDescriptor("(J)V"));
                            }
                            @Override public void accept(CodeBuilder code, CodeElement e) { code.with(e); }
                        }));
                } catch (Throwable t) { t.printStackTrace(); return null; }
            }
        });
    }

    static ClassTransform answer(String method, String value) {
        return ClassTransform.transformingMethodBodies(m -> m.methodName().equalsString(method), (code, e) -> {
            if (e instanceof java.lang.classfile.instruction.ReturnInstruction) code.pop().loadConstant(value);
            code.with(e);
        });
    }

    public static void save(long info) {
        try {
            var s = MemorySegment.ofAddress(info).reinterpret(40);
            byte[] code = MemorySegment.ofAddress(s.get(ValueLayout.JAVA_LONG, 32)).reinterpret(s.get(ValueLayout.JAVA_LONG, 24)).toArray(ValueLayout.JAVA_BYTE);
            Path p = out.resolve(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(code), 0, 8) + ".spv");
            if (!Files.exists(p)) Files.write(p, code);
        } catch (Throwable t) { t.printStackTrace(); }
    }
}
