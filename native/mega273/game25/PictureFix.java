/* AliLauncher, created and maintained by AliHashemYT.
 * 2.73: a help picture that cannot be loaded is left out instead of ending the game.
 *
 * YACL shows animated pictures (WebP, GIF) next to the settings of Controlify and other mods. They need java.awt and
 * javax.imageio, which the PS4's Java 25 does not have: opening the controller settings ended 26.4 with
 * NoClassDefFoundError java/awt/Image. In ImageRendererManager.registerOrGetImage every Supplier.get() becomes
 * KnotHooks.picture(Supplier), which gives a factory without a picture when a class is missing.
 * YACL then shows the text alone, as it does while a picture loads. Another shape: left alone. */
package org.alilauncher.port263;

import java.lang.classfile.*;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.constant.*;

public final class PictureFix {
    static final String TARGET = "dev.isxander.yacl3.gui.image.ImageRendererManager", FACTORY = "dev.isxander.yacl3.gui.image.ImageRendererFactory";
    private PictureFix() {}

    static boolean target(MethodModel m) { return m.methodName().equalsString("registerOrGetImage") && m.code().isPresent(); }
    static boolean get(CodeElement e) {
        return e instanceof InvokeInstruction i && i.opcode() == Opcode.INVOKEINTERFACE && i.owner().asInternalName().equals("java/util/function/Supplier")
            && i.name().equalsString("get") && i.type().equalsString("()Ljava/lang/Object;");
    }

    /** The rewritten class, or null when there is no such call. */
    static byte[] transform(byte[] original) {
        var cf = ClassFile.of();
        ClassModel model = cf.parse(original);
        if (!model.thisClass().asInternalName().equals(TARGET.replace('.', '/'))) return null;
        int found = 0;
        for (MethodModel m : model.methods()) if (target(m)) for (CodeElement e : m.code().get()) if (get(e)) found++;
        if (found == 0) return null;
        MethodTypeDesc type = MethodTypeDesc.of(ConstantDescs.CD_Object, ClassDesc.of("java.util.function.Supplier"), ConstantDescs.CD_Class);
        return cf.transformClass(model, ClassTransform.transformingMethodBodies(PictureFix::target, (b, e) -> {
            if (get(e)) b.ldc(ClassDesc.of(FACTORY)).invokestatic(ClassDesc.of(KnotHooks.class.getName()), "picture", type);
            else b.with(e);
        }));
    }

    /** A factory of YACL's own interface whose picture is never there; its error is the Exception YACL already handles. */
    static Object none(Class<?> factory, LinkageError missing) {
        return java.lang.reflect.Proxy.newProxyInstance(factory.getClassLoader(), new Class<?>[]{factory}, (self, method, args) -> switch (method.getName()) {
            case "requiresOffThreadPreparation" -> false;
            case "toString" -> "picture left out";
            case "hashCode" -> System.identityHashCode(self);
            case "equals" -> self == args[0];
            default -> throw new java.io.IOException("This picture needs a part of Java that the PS4 does not have (" + missing.getMessage() + ")");
        });
    }
}
