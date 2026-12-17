import java.io.*;
import java.lang.management.ManagementFactory;
import java.util.*;
import javax.sound.sampled.*;

/** AliLauncher by AliHashemYT. What 1.20.1 mods do with the Java pieces that are new in 2.77 (run on the PC with the classes of the PS4). */
public class Libraries17 {
    static void ok(boolean b, String what) { if (!b) throw new AssertionError(what); System.out.println("ok " + what); }
    public static class Bean { private int size; public int getSize() { return size; } public void setSize(int v) { size = v; } }

    public static void main(String[] a) throws Exception {
        ok(ModuleLayer.boot().findModule("java.desktop").isEmpty() && ModuleLayer.boot().findModule("jdk.management").isEmpty(), "the PC's own desktop and management classes are out of the way");
        var info = java.beans.Introspector.getBeanInfo(Bean.class); var bean = new Bean(); boolean found = false;
        for (var p : info.getPropertyDescriptors()) if (p.getName().equals("size")) { p.getWriteMethod().invoke(bean, 7); found = true; }
        ok(found && bean.getSize() == 7, "Cloth Config, YACL: bean properties");
        int[] seen = {0}; var support = new java.beans.PropertyChangeSupport(bean); support.addPropertyChangeListener(e -> seen[0]++); support.firePropertyChange("size", 1, 2); ok(seen[0] == 1, "property change");
        Class.forName("java.lang.instrument.Instrumentation"); ok(true, "Immediately Fast, Kotlin: java.lang.instrument");
        var d = ManagementFactory.getPlatformMXBean(com.sun.management.HotSpotDiagnosticMXBean.class);
        ok(d != null && "false".equals(d.getVMOption("UseFMA").getValue()), "com.sun.management options");
        var os = (com.sun.management.OperatingSystemMXBean) ManagementFactory.getOperatingSystemMXBean(); ok(os.getTotalMemorySize() > 0 && os.getProcessCpuLoad() == -1, "FancyMenu, Cobblemon: processor and memory " + os.getClass().getName());
        ok(ManagementFactory.getGarbageCollectorMXBeans() != null && ManagementFactory.getThreadMXBean() != null && ManagementFactory.getRuntimeMXBean().getVmName() != null, "the other beans still work");
        ok(!java.awt.Desktop.isDesktopSupported(), "no desktop"); Class.forName("java.awt.FontFormatException"); Class.forName("java.awt.FontMetrics");
        ok(new java.awt.font.FontRenderContext(null, true, true).isAntiAliased(), "font data");
        for (int type : new int[] {1, 2, 5, 6, 10}) { var picture = new java.awt.image.BufferedImage(4, 4, type); picture.setRGB(1, 2, 0xffffffff); ok(picture.getRGB(1, 2) == 0xffffffff, "picture of type " + type); }
        ok(new java.awt.geom.Area(new java.awt.Rectangle(1, 2, 3, 4)).contains(2, 3), "shapes");
        ok(new java.awt.datatransfer.StringSelection("x").getTransferData(java.awt.datatransfer.DataFlavor.stringFlavor).equals("x"), "data transfer");
        ok(AudioSystem.getMixerInfo().length >= 0 && !AudioSystem.isLineSupported(new DataLine.Info(TargetDataLine.class, new AudioFormat(48000, 16, 1, true, false))), "Simple Voice Chat: no microphone, no crash");
        byte[] sound = new byte[1600]; for (int i = 0; i < sound.length; i++) sound[i] = (byte) (i * 7); var file = new ByteArrayOutputStream();
        AudioSystem.write(new AudioInputStream(new ByteArrayInputStream(sound), new AudioFormat(8000, 16, 1, true, false), 800), AudioFileFormat.Type.WAVE, file);
        ok(Arrays.equals(AudioSystem.getAudioInputStream(new ByteArrayInputStream(file.toByteArray())).readAllBytes(), sound), "WAV written and read");
        System.setProperty("java.util.prefs.PreferencesFactory", "java.util.prefs.FileSystemPreferencesFactory"); System.setProperty("java.util.prefs.userRoot", a[0]); System.setProperty("java.util.prefs.systemRoot", a[0] + "/system");
        var node = java.util.prefs.Preferences.userRoot().node("ali"); node.put("k", "v"); ok(node.get("k", "").equals("v"), "OptiGUI: preferences");
        var server = com.sun.net.httpserver.HttpServer.create(new java.net.InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/", x -> { x.sendResponseHeaders(200, 2); x.getResponseBody().write("ok".getBytes()); x.close(); }); server.start();
        ok(new String(new java.net.URL("http://127.0.0.1:" + server.getAddress().getPort() + "/").openStream().readAllBytes()).equals("ok"), "Resourceful Config: small web server"); server.stop(0);
        System.out.println("LIBRARIES17_OK");
        System.exit(0);
    }
}
