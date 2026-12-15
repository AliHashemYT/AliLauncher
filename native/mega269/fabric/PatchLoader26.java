/* AliLauncher — created and maintained by AliHashemYT.
 * 2.68: builds fabric-loader-0.20.1+alilauncher.1.jar from the upstream fabric-loader-0.20.1.jar.
 * Three call sites change, each shape-checked (any other shape stops the build):
 *  1. KnotClassDelegate.loadClass: the "java." parent check also sends org.lwjgl., org.alilauncher. and
 *     org.ps4java. classes to Knot's parent loader (KnotHooks.parentFirst / loadParent).
 *  2. KnotClassDelegate.getRawClassByteArray: every returned class passes KnotHooks.transform.
 *  3. ModContainerImpl.obtainRootPath: the archive is first replaced by FabricRoots.root (a folder).
 * The upstream signature files are dropped (the classes changed); FabricPins pins the result.
 * Usage: java PatchLoader26.java <in.jar> <out.jar> */
import java.io.*;
import java.lang.classfile.*;
import java.lang.classfile.instruction.*;
import java.lang.constant.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

public class PatchLoader26 {
    static final String DELEGATE = "net/fabricmc/loader/impl/launch/knot/KnotClassDelegate.class";
    static final String CONTAINER = "net/fabricmc/loader/impl/ModContainerImpl.class";
    static final ClassDesc HOOKS = ClassDesc.of("org.alilauncher.port263.KnotHooks"), ROOTS = ClassDesc.of("org.alilauncher.port263.FabricRoots");
    static final ClassDesc STRING = ConstantDescs.CD_String, LOADER = ClassDesc.of("java.lang.ClassLoader"), PATH = ClassDesc.of("java.nio.file.Path");
    static final ClassDesc DELEGATE_DESC = ClassDesc.ofInternalName("net/fabricmc/loader/impl/launch/knot/KnotClassDelegate");

    public static void main(String[] a) throws Exception {
        Map<String, byte[]> out = new LinkedHashMap<>();
        try (ZipInputStream in = new ZipInputStream(new FileInputStream(a[0]))) {
            for (ZipEntry e; (e = in.getNextEntry()) != null; ) {
                String n = e.getName();
                if (n.matches("META-INF/[^/]+\\.(SF|RSA|DSA|EC)")) continue;
                byte[] b = in.readAllBytes();
                if (n.equals("META-INF/MANIFEST.MF")) b = manifest(b);
                else if (n.equals(DELEGATE)) b = delegate(b);
                else if (n.equals(CONTAINER)) b = container(b);
                out.put(n, b);
            }
        }
        if (!out.containsKey(DELEGATE) || !out.containsKey(CONTAINER)) throw new IOException("loader classes missing");
        try (ZipOutputStream z = new ZipOutputStream(new FileOutputStream(a[1]))) {
            for (var e : out.entrySet()) {
                ZipEntry ze = new ZipEntry(e.getKey());
                ze.setTime(315532800000L + 86400000L * 31);
                z.putNextEntry(ze); z.write(e.getValue()); z.closeEntry();
            }
        }
        System.out.println("patched " + a[1]);
    }

    /** Keeps the main attributes only (per-entry digests belong to the dropped signature). */
    static byte[] manifest(byte[] b) {
        String s = new String(b, java.nio.charset.StandardCharsets.UTF_8).replace("\r\n", "\n");
        int end = s.indexOf("\n\n");
        return ((end < 0 ? s : s.substring(0, end + 1)) + "\n").replace("\n", "\r\n").getBytes(java.nio.charset.StandardCharsets.UTF_8);
    }

    static byte[] delegate(byte[] b) throws IOException {
        var cf = ClassFile.of();
        ClassModel m = cf.parse(b);
        int[] n = new int[5]; // startsWith, getstatic, loadClass, raw returns, raw methods
        byte[] r = cf.transformClass(m, ClassTransform.transformingMethodBodies(
            mm -> mm.methodName().equalsString("loadClass") && mm.methodType().equalsString("(Ljava/lang/String;Z)Ljava/lang/Class;"),
            new CodeTransform() {
                int state = 0; // 0 before ldc "java.", 1 expect startsWith, 2 expect getstatic, 3 expect aload_1, 4 expect loadClass, 5 done
                public void accept(CodeBuilder cb, CodeElement e) {
                    if (state == 0 && e instanceof ConstantInstruction.LoadConstantInstruction l && "java.".equals(l.constantValue())) { cb.with(e); state = 1; return; }
                    if (state == 1 && e instanceof InvokeInstruction i && i.name().equalsString("startsWith") && i.owner().asSymbol().equals(STRING)) {
                        cb.invokestatic(HOOKS, "parentFirst", MethodTypeDesc.of(ConstantDescs.CD_boolean, STRING, STRING)); n[0]++; state = 2; return; }
                    if (state == 2 && e instanceof BranchInstruction) { cb.with(e); return; }
                    if (state == 2 && e instanceof FieldInstruction f && f.opcode() == Opcode.GETSTATIC && f.name().equalsString("PLATFORM_CLASS_LOADER")) {
                        cb.aload(0).getfield(DELEGATE_DESC, "parentClassLoader", LOADER); n[1]++; state = 3; return; }
                    if (state == 3 && e instanceof LoadInstruction) { cb.with(e); state = 4; return; }
                    if (state == 4 && e instanceof InvokeInstruction i && i.name().equalsString("loadClass") && i.owner().asSymbol().equals(LOADER)) {
                        cb.invokestatic(HOOKS, "loadParent", MethodTypeDesc.of(ConstantDescs.CD_Class, LOADER, STRING)); n[2]++; state = 5; return; }
                    if (state >= 1 && state <= 4 && e instanceof Instruction) throw new IllegalStateException("loadClass shape changed at state " + state + ": " + e);
                    cb.with(e);
                }
            }));
        r = cf.transformClass(cf.parse(r), ClassTransform.transformingMethodBodies(
            mm -> mm.methodName().equalsString("getRawClassByteArray") && mm.methodType().equalsString("(Ljava/lang/String;Z)[B"),
            (cb, e) -> {
                if (e instanceof ReturnInstruction ret && ret.opcode() == Opcode.ARETURN) {
                    cb.aload(1).swap().invokestatic(HOOKS, "transform", MethodTypeDesc.of(ConstantDescs.CD_byte.arrayType(), STRING, ConstantDescs.CD_byte.arrayType()));
                    n[3]++;
                }
                cb.with(e);
            }));
        for (MethodModel mm : m.methods()) if (mm.methodName().equalsString("getRawClassByteArray")) n[4]++;
        if (n[0] != 1 || n[1] != 1 || n[2] != 1 || n[4] != 1 || n[3] < 2) throw new IOException("KnotClassDelegate shape changed " + Arrays.toString(n));
        System.out.println("KnotClassDelegate: parent-first 1, raw-byte returns " + n[3]);
        return r;
    }

    static byte[] container(byte[] b) throws IOException {
        var cf = ClassFile.of();
        ClassModel m = cf.parse(b);
        int[] n = {0};
        byte[] r = cf.transformClass(m, ClassTransform.transformingMethods(
            mm -> mm.methodName().equalsString("obtainRootPath") && mm.methodType().equalsString("(Ljava/nio/file/Path;)Ljava/nio/file/Path;")
                && mm.flags().has(java.lang.reflect.AccessFlag.STATIC),
            MethodTransform.transformingCode(new CodeTransform() {
                public void atStart(CodeBuilder cb) { cb.aload(0).invokestatic(ROOTS, "root", MethodTypeDesc.of(PATH, PATH)).astore(0); n[0]++; }
                public void accept(CodeBuilder cb, CodeElement e) { cb.with(e); }
            })));
        if (n[0] != 1) throw new IOException("ModContainerImpl.obtainRootPath shape changed");
        System.out.println("ModContainerImpl: obtainRootPath hook 1");
        return r;
    }
}
