/* AliLauncher, created and maintained by AliHashemYT.
 * 2.70: class loader for one Minecraft version of 1.13 to 1.20.4 and its own libraries.
 *
 * The JVM's class path holds the libraries of 1.20.1. Nothing of them may reach another version, so this loader never
 * asks the app class loader, with two exceptions that must stay single: org.lwjgl (its native code is linked into the
 * program and bound to those classes) and org.ps4java.
 * Archives stay open: reopening them for every class is slow on the console. */
package org.ps4java.generic;

import java.io.*;
import java.net.*;
import java.security.*;
import java.util.*;
import java.util.jar.*;
import java.util.zip.ZipFile;

public final class GenericLoader extends URLClassLoader {
    static { registerAsParallelCapable(); }
    static final int MAX_ARCHIVES = 128, MAX_CLASS = 16 << 20;
    /** log4j 2.8.1 to 2.14.1 (Minecraft 1.13 to 1.18) would load code from the internet through this class. */
    static final String JNDI = "org.apache.logging.log4j.core.lookup.JndiLookup";
    private static final ClassLoader PLATFORM = ClassLoader.getPlatformClassLoader();
    private final ClassLoader bridge;
    private final Map<String, List<JarFile>> packages = new HashMap<>();
    private final Map<JarFile, URL> sources = new LinkedHashMap<>();

    public GenericLoader(URL[] urls, ClassLoader bridge) throws IOException {
        super("generic17", urls, PLATFORM);
        this.bridge = bridge;
        if (urls.length > MAX_ARCHIVES) throw new IOException("Too many game archives: " + urls.length);
        try {
            for (URL url : urls) {
                if (!"file".equals(url.getProtocol())) throw new IOException("Game archives must be local files");
                JarFile jar;
                try { jar = new JarFile(new File(url.toURI()), true, ZipFile.OPEN_READ, JarFile.runtimeVersion()); }
                catch (URISyntaxException e) { throw new IOException("Invalid archive path", e); }
                sources.put(jar, url);
                Set<String> mine = new HashSet<>();
                jar.versionedStream().forEach(e -> {
                    String n = e.getName();
                    if (n.endsWith(".class") && mine.add(n.substring(0, Math.max(0, n.lastIndexOf('/'))))) packages.computeIfAbsent(n.substring(0, Math.max(0, n.lastIndexOf('/'))), k -> new ArrayList<>(1)).add(jar);
                });
            }
        } catch (IOException | RuntimeException failure) {
            try { close(); } catch (IOException second) { failure.addSuppressed(second); }
            throw failure;
        }
    }

    /** Packages that exist once for the whole process. */
    static boolean shared(String className) { return className.startsWith("org.lwjgl.") || className.startsWith("org.ps4java."); }

    @Override protected Class<?> loadClass(String name, boolean resolve) throws ClassNotFoundException {
        synchronized (getClassLoadingLock(name)) {
            Class<?> c = findLoadedClass(name);
            if (c == null) {
                if (name.startsWith("java.")) c = PLATFORM.loadClass(name);
                else if (shared(name)) c = bridge.loadClass(name);
                else try { c = findClass(name); } catch (ClassNotFoundException notMine) {
                    if (name.equals(JNDI)) throw notMine;
                    c = PLATFORM.loadClass(name);
                }
            }
            if (resolve) resolveClass(c);
            return c;
        }
    }

    /** Fabric's loader first asks its parent where a class file is, so shared packages must answer too. */
    @Override public URL getResource(String name) {
        if (shared(name.replace('/', '.'))) return bridge.getResource(name);
        URL own = findResource(name);
        return own != null ? own : PLATFORM.getResource(name);
    }

    @Override public Enumeration<URL> getResources(String name) throws IOException {
        if (shared(name.replace('/', '.'))) return bridge.getResources(name);
        List<URL> all = Collections.list(findResources(name));
        all.addAll(Collections.list(PLATFORM.getResources(name)));
        return Collections.enumeration(all);
    }

    @Override protected Class<?> findClass(String name) throws ClassNotFoundException {
        if (name.equals(JNDI)) throw new ClassNotFoundException(name + " is blocked by AliLauncher");
        int dot = name.lastIndexOf('.');
        String folder = dot < 0 ? "" : name.substring(0, dot).replace('.', '/'), file = name.replace('.', '/') + ".class";
        for (JarFile jar : packages.getOrDefault(folder, List.of())) {
            JarEntry entry = jar.getJarEntry(file);
            if (entry == null) continue;
            try {
                byte[] bytes;
                try (InputStream in = jar.getInputStream(entry)) { bytes = in.readNBytes(MAX_CLASS + 1); }
                if (bytes.length > MAX_CLASS) throw new IOException("Class is too big");
                // Only complete after the entry was read. Without them the game calls itself "(Modded)".
                CodeSource source = new CodeSource(sources.get(jar), entry.getCertificates());
                bytes = ClassRedirect.apply(name, bytes);
                if (dot > 0 && getDefinedPackage(name.substring(0, dot)) == null) {
                    try { definePackage(name.substring(0, dot), null, null, null, null, null, null, null); }
                    catch (IllegalArgumentException otherThreadWasFaster) {}
                }
                return defineClass(name, bytes, 0, bytes.length, source);
            } catch (IOException | SecurityException failure) { throw new ClassNotFoundException(name, failure); }
        }
        throw new ClassNotFoundException(name);
    }

    @Override public void close() throws IOException {
        IOException failure = null;
        try { super.close(); } catch (IOException e) { failure = e; }
        for (JarFile jar : sources.keySet()) try { jar.close(); } catch (IOException e) { if (failure == null) failure = e; else failure.addSuppressed(e); }
        if (failure != null) throw failure;
    }
}
