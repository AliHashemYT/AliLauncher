/* AliLauncher, created and maintained by AliHashemYT. PC tests only.
 * Puts HostInput in front of a few methods of the official LWJGL GLFW class. The PC's own mouse, keyboard and pointer
 * stay out of the test (and the test does not touch them), and every picture can be looked at before it is shown.
 * Usage: java PatchHostGlfw.java <lwjgl-glfw.jar> <classes folder>   (Java 25) */
import java.lang.classfile.*;
import java.lang.constant.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.ZipFile;

public class PatchHostGlfw {
    static final Set<String> REPLACED = Set.of("glfwSetCursorPosCallback", "glfwSetMouseButtonCallback", "glfwSetKeyCallback", "glfwSetCharCallback", "glfwSetCharModsCallback",
        "glfwSetScrollCallback", "glfwSetWindowFocusCallback", "glfwSetCursorPos", "glfwGetCursorPos", "glfwSetInputMode", "glfwGetKey", "glfwGetMouseButton"),
        BEFORE = Set.of("glfwSwapBuffers", "glfwCreateWindow");

    public static void main(String[] a) throws Exception {
        byte[] b;
        try (ZipFile z = new ZipFile(a[0])) { b = z.getInputStream(z.getEntry("org/lwjgl/glfw/GLFW.class")).readAllBytes(); }
        ClassDesc hook = ClassDesc.of("org.ps4java.generic.HostInput");
        Set<String> found = new TreeSet<>();
        byte[] out = ClassFile.of().transformClass(ClassFile.of().parse(b), (cb, e) -> {
            if (!(e instanceof MethodModel m) || m.code().isEmpty()) { cb.with(e); return; }
            String n = m.methodName().stringValue();
            MethodTypeDesc t = m.methodTypeSymbol();
            boolean replace = REPLACED.contains(n), before = BEFORE.contains(n);
            if (!replace && !before) { cb.with(e); return; }
            found.add(n + t.descriptorString());
            cb.withMethodBody(m.methodName(), m.methodType(), m.flags().flagsMask(), c -> {
                int slot = 0;
                for (ClassDesc p : t.parameterList()) { TypeKind k = TypeKind.from(p); c.loadLocal(k, slot); slot += k.slotSize(); }
                c.invokestatic(hook, n, before ? t.changeReturnType(ConstantDescs.CD_void) : t);
                if (replace) { c.return_(TypeKind.from(t.returnType())); return; }
                for (CodeElement x : m.code().get()) c.with(x);
            });
        });
        Path to = Path.of(a[1], "org/lwjgl/glfw/GLFW.class");
        Files.createDirectories(to.getParent());
        Files.write(to, out);
        System.out.println(found);
    }
}
