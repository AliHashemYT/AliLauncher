/* AliLauncher by AliHashemYT. Link-check a boot jar against a Minecraft version's real classpath.
 *
 * For every class in the boot jar: every class in its constant pool must load, and every field access and
 * method invocation instruction must resolve as the JVM resolves it (JVMS 5.4.3), against the boot jar +
 * the version's client and libraries (+ the running JDK):
 *  - exact name and descriptor, searched through superclasses and then all superinterfaces;
 *  - invokestatic/getstatic/putstatic need a static member, every other instruction an instance member;
 *  - static interface methods are not inherited (not found through a subclass or subinterface);
 *  - Methodref vs InterfaceMethodref must match whether the owner is an interface;
 *  - the member and its class must be accessible from the referencing class.
 * Each break is one the JVM would raise at run time as NoClassDefFoundError, NoSuchFieldError,
 * NoSuchMethodError, IncompatibleClassChangeError or IllegalAccessError. 2.63's review found such a
 * break (authlib 13 dropped MinecraftClient.unauthenticated(Proxy)) that a name-level scan missed.
 *
 * usage: java BootLinkCheck.java <boot.jar> <classpath entry>...   (exit 1 when anything is unresolved)
 */
import java.lang.classfile.*;
import java.lang.classfile.constantpool.*;
import java.lang.classfile.instruction.*;
import java.lang.invoke.MethodType;
import java.lang.reflect.*;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.*;
import java.util.*;
import java.util.zip.ZipFile;

public class BootLinkCheck {
    static ClassLoader loader;

    static Class<?> load(String internal) throws ClassNotFoundException {
        return Class.forName(internal.replace('/', '.'), false, loader);
    }
    static String pkg(Class<?> c) { String n = c.getName(); int i = n.lastIndexOf('.'); return i < 0 ? "" : n.substring(0, i); }
    static boolean samePackage(Class<?> a, Class<?> b) { return pkg(a).equals(pkg(b)) && a.getClassLoader() == b.getClassLoader(); }
    static boolean classAccessible(Class<?> from, Class<?> c) {
        while (c.isArray()) c = c.getComponentType();
        return c.isPrimitive() || Modifier.isPublic(c.getModifiers()) || samePackage(from, c);
    }
    static boolean memberAccessible(Class<?> from, Member m, Class<?> via) {
        int f = m.getModifiers(); Class<?> d = m.getDeclaringClass();
        if (Modifier.isPublic(f)) return true;
        if (Modifier.isPrivate(f)) return d == from || d.getNestHost() == from.getNestHost();
        if (samePackage(from, d)) return true;
        return Modifier.isProtected(f) && d.isAssignableFrom(from);
    }
    /* Superclasses first, then every superinterface of every class in the chain (JVMS method/field lookup order). */
    static List<Class<?>> lookupOrder(Class<?> c) {
        List<Class<?>> out = new ArrayList<>();
        for (Class<?> k = c; k != null; k = k.getSuperclass()) out.add(k);
        Set<Class<?>> seen = new LinkedHashSet<>(); Deque<Class<?>> q = new ArrayDeque<>();
        for (Class<?> k : new ArrayList<>(out)) q.addAll(List.of(k.getInterfaces()));
        while (!q.isEmpty()) { Class<?> i = q.pop(); if (seen.add(i)) q.addAll(List.of(i.getInterfaces())); }
        out.addAll(seen);
        if (c.isInterface() && !out.contains(Object.class)) out.add(Object.class);
        return out;
    }
    static String desc(Method m) { return MethodType.methodType(m.getReturnType(), m.getParameterTypes()).descriptorString(); }

    static String checkMethod(Class<?> from, Class<?> owner, String name, String d, Opcode op, boolean interfaceRef) {
        if (owner.isArray()) return null; // clone/Object methods on arrays
        if (interfaceRef != owner.isInterface()) return "Methodref/InterfaceMethodref kind does not match " + owner.getName();
        if (!classAccessible(from, owner)) return "class not accessible";
        boolean wantStatic = op == Opcode.INVOKESTATIC;
        if (name.equals("<init>")) {
            for (Constructor<?> c : owner.getDeclaredConstructors())
                if (MethodType.methodType(void.class, c.getParameterTypes()).descriptorString().equals(d))
                    return memberAccessible(from, c, owner) ? null : "constructor not accessible";
            return "no such constructor";
        }
        for (Class<?> k : lookupOrder(owner)) {
            for (Method m : k.getDeclaredMethods()) {
                boolean poly = (k == java.lang.invoke.MethodHandle.class || k == java.lang.invoke.VarHandle.class)
                        && m.isVarArgs() && Modifier.isNative(m.getModifiers());
                if (!m.getName().equals(name) || !(poly || desc(m).equals(d))) continue;
                boolean isStatic = Modifier.isStatic(m.getModifiers());
                if (isStatic && k.isInterface() && k != owner) continue; // static interface methods are not inherited
                if (isStatic != wantStatic) return (isStatic ? "static" : "instance") + " method used by " + op;
                return memberAccessible(from, m, owner) ? null : "method not accessible";
            }
        }
        return "no such method";
    }
    static String checkField(Class<?> from, Class<?> owner, String name, String d, Opcode op) {
        if (!classAccessible(from, owner)) return "class not accessible";
        boolean wantStatic = op == Opcode.GETSTATIC || op == Opcode.PUTSTATIC;
        for (Class<?> k : lookupOrder(owner))
            for (Field f : k.getDeclaredFields())
                if (f.getName().equals(name) && f.getType().descriptorString().equals(d)) {
                    if (Modifier.isStatic(f.getModifiers()) != wantStatic) return "static/instance mismatch for " + op;
                    return memberAccessible(from, f, owner) ? null : "field not accessible";
                }
        return "no such field";
    }

    public static void main(String[] a) throws Exception {
        List<URL> urls = new ArrayList<>();
        for (String p : a) urls.add(Path.of(p).toUri().toURL());
        loader = new URLClassLoader(urls.toArray(URL[]::new), ClassLoader.getPlatformClassLoader());
        int refs = 0; List<String> bad = new ArrayList<>();
        try (ZipFile z = new ZipFile(a[0])) {
            for (var e : Collections.list(z.entries())) {
                if (!e.getName().endsWith(".class")) continue;
                ClassModel cm = ClassFile.of().parse(z.getInputStream(e).readAllBytes());
                String self = cm.thisClass().asInternalName();
                Class<?> from;
                try { from = load(self); } catch (Throwable t) { bad.add(self + " -> cannot load itself: " + t); continue; }
                for (PoolEntry pe : cm.constantPool())
                    if (pe instanceof ClassEntry ce) {
                        refs++;
                        try { load(ce.asInternalName()); } catch (ClassNotFoundException | LinkageError x) { bad.add(self + " -> class " + ce.asInternalName() + " " + x); }
                    }
                for (MethodModel mm : cm.methods()) {
                    var code = mm.code(); if (code.isEmpty()) continue;
                    for (CodeElement ce : code.get()) {
                        try {
                            String problem = null, what = null;
                            if (ce instanceof InvokeInstruction ii) {
                                refs++;
                                what = ii.opcode() + " " + ii.owner().asInternalName() + "." + ii.name().stringValue() + ii.type().stringValue();
                                problem = checkMethod(from, load(ii.owner().asInternalName()), ii.name().stringValue(), ii.type().stringValue(), ii.opcode(), ii.isInterface());
                            } else if (ce instanceof FieldInstruction fi) {
                                refs++;
                                what = fi.opcode() + " " + fi.owner().asInternalName() + "." + fi.name().stringValue() + ":" + fi.type().stringValue();
                                problem = checkField(from, load(fi.owner().asInternalName()), fi.name().stringValue(), fi.type().stringValue(), fi.opcode());
                            }
                            if (problem != null) bad.add(self + "." + mm.methodName().stringValue() + " -> " + what + ": " + problem);
                        } catch (ClassNotFoundException | LinkageError x) {
                            bad.add(self + "." + mm.methodName().stringValue() + " -> " + x);
                        }
                    }
                }
            }
        }
        System.out.println("BOOT_LINK_CHECK refs=" + refs + " unresolved=" + bad.size());
        bad.forEach(b -> System.out.println("  UNRESOLVED " + b));
        System.exit(bad.isEmpty() ? 0 : 1);
    }
}
