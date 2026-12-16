/* AliLauncher - created and maintained by AliHashemYT.
 * 2.69: lets Controlify 4.1.0 use the SDL3 that Minecraft 26.4 already runs.
 *
 * Controlify loads its own SDL library with the foreign function API; on the PS4 nothing can be loaded at
 * runtime, so its controller support stayed off. Its loader has a hook for "SDL from LWJGL" that always
 * answers Optional.empty():
 *   private static Optional loadFromLwjgl(List) { return Optional.empty(); }
 * Exactly that body is replaced by: return KnotHooks.sharedSdl(SDLNativesLoader.class).
 * Any other shape (a different Controlify version) is left alone and controller support stays off. */
package org.alilauncher.port263;

import java.lang.classfile.*;
import java.lang.classfile.instruction.*;
import java.lang.constant.*;
import java.util.List;

public final class ControlifySdlFix {
    static final String TARGET = "dev.isxander.controlify.impl.driver.sdl.SDLNativesLoader";
    static final String METHOD = "loadFromLwjgl", METHOD_TYPE = "(Ljava/util/List;)Ljava/util/Optional;";
    private ControlifySdlFix() {}

    /** The rewritten class, or null if it is not the known shape. */
    static byte[] transform(byte[] original) {
        var cf = ClassFile.of();
        ClassModel model = cf.parse(original);
        if (!model.thisClass().asInternalName().equals(TARGET.replace('.', '/'))) return null;
        int found = 0;
        for (MethodModel m : model.methods()) if (target(m) && known(m)) found++;
        if (found != 1) return null;
        MethodTypeDesc type = MethodTypeDesc.of(ClassDesc.of("java.util.Optional"), ConstantDescs.CD_Class);
        return cf.transformClass(model, ClassTransform.transformingMethodBodies(ControlifySdlFix::target, (b, e) -> {
            if (e instanceof InvokeInstruction) {
                b.ldc(ClassDesc.of(TARGET));
                b.invokestatic(ClassDesc.of(KnotHooks.class.getName()), "sharedSdl", type);
            } else b.with(e);
        }));
    }

    static boolean target(MethodModel m) { return m.methodName().equalsString(METHOD) && m.methodType().equalsString(METHOD_TYPE); }

    static boolean known(MethodModel m) {
        if (!m.flags().has(java.lang.reflect.AccessFlag.STATIC) || m.code().isEmpty()) return false;
        List<Instruction> code = m.code().get().elementStream().filter(e -> e instanceof Instruction).map(e -> (Instruction) e).toList();
        return code.size() == 2 && code.get(0) instanceof InvokeInstruction i && i.opcode() == Opcode.INVOKESTATIC
            && i.owner().asInternalName().equals("java/util/Optional") && i.name().equalsString("empty")
            && code.get(1).opcode() == Opcode.ARETURN;
    }
}
