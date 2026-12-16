/* AliLauncher, created and maintained by AliHashemYT.
 * 2.71: lets FabricLaunch know that the game reached its first screen (title or first-start question).
 * Screen.init(int,int) calls KnotHooks.screenShown(this) first; nothing else changes. Only then does a new set of
 * automatic mods count as good. Another shape: left alone, and 120 seconds alive count instead. */
package org.alilauncher.port263;

import java.lang.classfile.*;
import java.lang.constant.*;
import java.lang.reflect.AccessFlag;

public final class ScreenHook {
    static final String TARGET = "net.minecraft.client.gui.screens.Screen";
    private ScreenHook() {}

    static boolean target(MethodModel m) { return m.methodName().equalsString("init") && m.methodType().equalsString("(II)V"); }

    /** The rewritten class, or null when there is not exactly one instance init(II)V with code. */
    static byte[] transform(byte[] original) {
        var cf = ClassFile.of();
        ClassModel model = cf.parse(original);
        if (!model.thisClass().asInternalName().equals(TARGET.replace('.', '/'))) return null;
        int found = 0;
        for (MethodModel m : model.methods()) if (target(m)) {
            if (m.flags().has(AccessFlag.STATIC) || m.code().isEmpty()) return null;
            found++;
        }
        if (found != 1) return null;
        MethodTypeDesc type = MethodTypeDesc.of(ConstantDescs.CD_void, ConstantDescs.CD_Object);
        return cf.transformClass(model, ClassTransform.transformingMethodBodies(ScreenHook::target, new CodeTransform() {
            @Override public void atStart(CodeBuilder b) { b.aload(0).invokestatic(ClassDesc.of(KnotHooks.class.getName()), "screenShown", type); }
            @Override public void accept(CodeBuilder b, CodeElement e) { b.with(e); }
        }));
    }
}
