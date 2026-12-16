/* AliLauncher — created and maintained by AliHashemYT.
 * 2.63: from 26.4, NativeLibrariesBootstrap.loadLibraries() calls loadJNA(), which calls
 * com.sun.jna.Native.getLastError() and turns any failure into a crash report. Orbis has no
 * JNA dispatch library (26.3 never needed one at startup), so the call would stop the game
 * before its window opens. This rewrites only that method's body to a plain return.
 *
 * Shape-checked, not hash-pinned, so later releases keep working while the method looks the
 * same: no loadJNA()V at all (26.3) installs nothing; exactly one static loadJNA()V whose first
 * instruction is invokestatic com/sun/jna/Native.getLastError()I is rewritten; any other shape
 * fails closed with a clear message instead of silently changing unknown code. */
package org.alilauncher.port263;

import java.io.IOException;
import java.lang.classfile.*;
import java.lang.classfile.instruction.InvokeInstruction;
import java.lang.constant.ClassDesc;
import java.lang.invoke.MethodHandles;
import java.lang.reflect.AccessFlag;

public final class JnaBootstrapFix {
    static final String PACKAGE = "com.mojang.blaze3d.platform.";
    static final String TARGET = PACKAGE + "NativeLibrariesBootstrap";
    static final String ANCHOR = TARGET + "$LibraryLoadEntry";
    static final ClassDesc NATIVE = ClassDesc.of("com.sun.jna.Native");
    private JnaBootstrapFix() {}

    public static void install() throws Exception {
        ClassLoader loader = JnaBootstrapFix.class.getClassLoader();
        byte[] original;
        try (var in = loader.getResourceAsStream(TARGET.replace('.', '/') + ".class")) {
            if (in == null) { System.out.println("ALI263 JNA bootstrap: no NativeLibrariesBootstrap, nothing to change"); return; }
            original = in.readAllBytes();
        }
        byte[] bytes = transform(original);
        if (bytes == null) { System.out.println("ALI263 JNA bootstrap: no loadJNA, nothing to change"); return; }
        Class<?> anchor;
        try { anchor = Class.forName(ANCHOR, false, loader); }
        catch (ClassNotFoundException e) { throw new IOException("JNA bootstrap fix: package anchor " + ANCHOR + " missing", e); }
        var lookup = MethodHandles.privateLookupIn(anchor, MethodHandles.lookup());
        if (!lookup.defineClass(bytes).getName().equals(TARGET)) throw new IOException("JNA bootstrap fix defined an unexpected class");
        System.out.println("ALI263 JNA bootstrap: loadJNA replaced by a no-op (Orbis has no JNA dispatch library)");
    }

    /** Returns the rewritten class, or null when the class has no loadJNA()V. */
    static byte[] transform(byte[] original) throws IOException {
        var cf = ClassFile.of();
        ClassModel model = cf.parse(original);
        if (!model.thisClass().asInternalName().equals(TARGET.replace('.', '/'))) throw new IOException("JNA bootstrap fix: unexpected class name");
        int found = 0;
        for (MethodModel m : model.methods()) {
            if (!m.methodName().equalsString("loadJNA")) continue;
            found++;
            if (!m.methodType().equalsString("()V") || !m.flags().has(AccessFlag.STATIC))
                throw new IOException("JNA bootstrap fix: loadJNA has an unexpected signature; AliLauncher needs an update for this Minecraft version");
            CodeModel code = m.code().orElseThrow(() -> new IOException("JNA bootstrap fix: loadJNA has no code"));
            Instruction first = null;
            for (CodeElement e : code) if (e instanceof Instruction i) { first = i; break; }
            if (!(first instanceof InvokeInstruction call) || call.opcode() != Opcode.INVOKESTATIC
                || !call.owner().asSymbol().equals(NATIVE) || !call.name().equalsString("getLastError") || !call.type().equalsString("()I"))
                throw new IOException("JNA bootstrap fix: loadJNA changed shape; AliLauncher needs an update for this Minecraft version");
        }
        if (found == 0) return null;
        if (found != 1) throw new IOException("JNA bootstrap fix: more than one loadJNA");
        return cf.transformClass(model, (builder, element) -> {
            if (element instanceof MethodModel m && m.methodName().equalsString("loadJNA")) {
                builder.withMethod(m.methodName(), m.methodType(), m.flags().flagsMask(), mb -> mb.withCode(c -> c.return_()));
            } else builder.with(element);
        });
    }
}
