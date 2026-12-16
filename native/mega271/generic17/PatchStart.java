/* AliLauncher, created and maintained by AliHashemYT.
 * 2.71: RealMinecraftStart.run first asks for the generic Java 17 start:
 *     if (Boolean.getBoolean("ps4java.generic17")) return GenericGame.run(configuration, log, events);
 * inside the method's own failure handler. Without that property the method goes on exactly as before; every other
 * method is compared with the original. A class that has the branch already is left alone.
 * Usage: java PatchStart.java <RealMinecraftStart.class>   (Java 25 on the PC) */
import java.lang.classfile.*;
import java.lang.classfile.instruction.*;
import java.lang.constant.*;
import java.nio.file.*;
import java.util.*;

public class PatchStart {
    static final String NAME = "run", TYPE = "(Ljava/lang/String;Ljava/lang/String;Z)I", KEY = "ps4java.generic17";

    public static void main(String[] a) throws Exception {
        Path file = Path.of(a[0]);
        byte[] before = Files.readAllBytes(file);
        ClassModel was = ClassFile.of().parse(before);
        if (!was.thisClass().asInternalName().equals("org/ps4java/launch/RealMinecraftStart")) throw new IllegalStateException("another class");
        if (code(was).stream().anyMatch(s -> s.contains(KEY))) { System.out.println("RealMinecraftStart: generic17 branch is there already"); return; }
        int[] n = {0};
        byte[] after = ClassFile.of().transformClass(was, ClassTransform.transformingMethodBodies(PatchStart::run, new CodeTransform() {
            public void accept(CodeBuilder cb, CodeElement e) {
                // The first instruction is inside the try range that logs a failure and throws it again.
                if (n[0] == 0 && e instanceof Instruction) {
                    if (!(e instanceof ConstantInstruction.LoadConstantInstruction l) || !"ps4java.legacy189".equals(l.constantValue())) throw new IllegalStateException("run() begins in another way: " + e);
                    n[0]++;
                    Label old = cb.newLabel();
                    cb.ldc(KEY).invokestatic(ClassDesc.of("java.lang.Boolean"), "getBoolean", MethodTypeDesc.of(ConstantDescs.CD_boolean, ConstantDescs.CD_String)).ifeq(old)
                        .aload(0).aload(1).iload(2).invokestatic(ClassDesc.of("org.ps4java.generic.GenericGame"), "run", MethodTypeDesc.ofDescriptor(TYPE)).ireturn().labelBinding(old);
                }
                cb.with(e);
            }
        }));
        ClassModel now = ClassFile.of().parse(after);
        if (n[0] != 1 || now.methods().size() != was.methods().size() || now.majorVersion() != was.majorVersion()) throw new IllegalStateException("unexpected result");
        for (int i = 0; i < was.methods().size(); i++) {
            MethodModel x = was.methods().get(i), y = now.methods().get(i);
            List<String> p = text(x), q = text(y);
            if (run(x)) { if (q.size() != p.size() + 8 || !q.subList(8, q.size()).equals(p)) throw new IllegalStateException("run() changed elsewhere"); }
            else if (!x.methodName().stringValue().equals(y.methodName().stringValue()) || !p.equals(q)) throw new IllegalStateException("another method changed");
        }
        Files.write(file, after);
        System.out.println("RealMinecraftStart: generic17 branch added, " + (was.methods().size() - 1) + " other methods are the same");
    }

    static boolean run(MethodModel m) { return m.methodName().equalsString(NAME) && m.methodType().equalsString(TYPE); }
    static List<String> code(ClassModel c) { return text(c.methods().stream().filter(PatchStart::run).findFirst().orElseThrow()); }

    /** The instructions without positions and pool numbers. */
    static List<String> text(MethodModel m) {
        List<String> out = new ArrayList<>();
        if (m.code().isEmpty()) return out;
        for (CodeElement e : m.code().get()) if (e instanceof Instruction i) out.add(switch (i) {
            case InvokeInstruction v -> v.opcode() + " " + v.owner().asInternalName() + "." + v.name().stringValue() + v.type().stringValue();
            case FieldInstruction f -> f.opcode() + " " + f.owner().asInternalName() + "." + f.name().stringValue() + f.type().stringValue();
            case ConstantInstruction c -> "constant " + c.constantValue();
            case LoadInstruction l -> "load " + l.typeKind() + l.slot();
            case StoreInstruction s -> "store " + s.typeKind() + s.slot();
            case TypeCheckInstruction t -> t.opcode() + " " + t.type().asInternalName();
            case NewObjectInstruction o -> "new " + o.className().asInternalName();
            case NewReferenceArrayInstruction o -> "array " + o.componentType().asInternalName();
            case IncrementInstruction c -> "increment " + c.slot() + " " + c.constant();
            case BranchInstruction b -> b.opcode().toString().replace("_W", "");
            default -> i.opcode().toString();
        });
        return out;
    }
}
