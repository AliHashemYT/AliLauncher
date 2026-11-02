import java.nio.file.Path;
import java.util.*;
import jdk.internal.jimage.ImageReader;

public final class ImageCompare {
    public static void main(String[] args) throws Exception {
        try (ImageReader old = ImageReader.open(Path.of(args[0]));
             ImageReader next = ImageReader.open(Path.of(args[1]))) {
            Set<String> a = new TreeSet<>(Arrays.asList(old.getEntryNames()));
            Set<String> b = new TreeSet<>(Arrays.asList(next.getEntryNames()));
            a.removeIf(n -> n.startsWith("/packages") || n.startsWith("/modules"));
            b.removeIf(n -> n.startsWith("/packages") || n.startsWith("/modules"));
            Set<String> removed = new TreeSet<>(a); removed.removeAll(b);
            if (!removed.isEmpty()) throw new AssertionError("removed " + removed);
            Set<String> added = new TreeSet<>(b); added.removeAll(a);
            if (added.isEmpty() || added.stream().anyMatch(n -> !n.startsWith("/java.desktop/java/awt/font/")))
                throw new AssertionError("unexpected additions " + added);
            int changed = 0, preserved = 0;
            for (String n : a) {
                byte[] before = old.getResource(n), after = next.getResource(n);
                if (Arrays.equals(before, after)) { ++preserved; continue; }
                if (!n.equals("/java.desktop/module-info.class")
                        && !n.startsWith("/java.base/jdk/internal/module/SystemModules$")
                        && !n.equals("/java.base/jdk/internal/module/SystemModulesMap.class"))
                    throw new AssertionError("unexpected changed entry " + n);
                ++changed;
            }
            System.out.println("IMAGE_COMPARE preserved="+preserved+" changed="+changed+" added="+added.size());
            for (String n : added) System.out.println("ADDED " + n);
        }
    }
}
