import java.io.*;
import java.lang.management.*;
import javax.sound.sampled.*;

/** AliLauncher by AliHashemYT. What mods do with the Java pieces that are new in 2.77 (run on the PC with the classes of the PS4 image). */
public class Libraries277 {
    static void ok(boolean b, String what) { if (!b) throw new AssertionError(what); System.out.println("ok " + what); }

    public static void main(String[] a) throws Exception {
        // Iris: AdvancedShadowCullingFrustum.<clinit>
        var d = ManagementFactory.getPlatformMXBean(com.sun.management.HotSpotDiagnosticMXBean.class);
        ok(d != null && !Boolean.parseBoolean(d.getVMOption("UseFMA").getValue()), "Iris reads UseFMA: " + d.getVMOption("UseFMA").getValue());
        ok(d.getClass().getName().contains("PlatformMBeanProviderImpl"), "the PS4's own class answers, not the PC's");
        try { d.getVMOption("NoSuchOption"); ok(false, "unknown option"); } catch (IllegalArgumentException e) { ok(true, "an unknown option is refused"); }
        // FancyMenu, Spark
        var os = ManagementFactory.getOperatingSystemMXBean();
        ok(os instanceof com.sun.management.OperatingSystemMXBean, "operating system bean: " + os.getClass().getName());
        var sun = (com.sun.management.OperatingSystemMXBean) os;
        ok(sun.getTotalMemorySize() > 0 && sun.getFreeMemorySize() > 0 && sun.getProcessCpuLoad() == -1, "memory " + sun.getTotalMemorySize() + ", load not available");
        ok(ManagementFactory.getPlatformMXBeans(com.sun.management.OperatingSystemMXBean.class).size() == 1, "one system bean");
        ok(ManagementFactory.getPlatformMBeanServer().isRegistered(new javax.management.ObjectName("java.lang:type=OperatingSystem")), "bean server");
        ok(ManagementFactory.getGarbageCollectorMXBeans() != null && ManagementFactory.getThreadMXBean() != null && ManagementFactory.getRuntimeMXBean().getVmName() != null, "the other beans still work");
        Class.forName("java.lang.instrument.Instrumentation"); ok(true, "java.lang.instrument");
        ok(javax.xml.crypto.dsig.XMLSignatureFactory.getInstance("DOM") != null, "java.xml.crypto");
        // Links in mods: no desktop, and no crash
        ok(!java.awt.Desktop.isDesktopSupported(), "no desktop");
        try { java.awt.Desktop.getDesktop(); ok(false, "getDesktop"); } catch (UnsupportedOperationException e) { ok(true, "getDesktop is refused politely"); }
        // Voice chat, FancyMenu: no microphone and no line, but sound files are read and converted
        ok(AudioSystem.getMixerInfo().length >= 0 && !AudioSystem.isLineSupported(new DataLine.Info(TargetDataLine.class, new AudioFormat(48000, 16, 1, true, false))), "no microphone: " + AudioSystem.getMixerInfo().length + " mixers");
        var format = new AudioFormat(8000, 16, 1, true, false); byte[] sound = new byte[1600]; for (int i = 0; i < sound.length; i++) sound[i] = (byte) (i * 7);
        var file = new ByteArrayOutputStream();
        AudioSystem.write(new AudioInputStream(new ByteArrayInputStream(sound), format, 800), AudioFileFormat.Type.WAVE, file);
        var back = AudioSystem.getAudioInputStream(new ByteArrayInputStream(file.toByteArray()));
        ok(java.util.Arrays.equals(back.readAllBytes(), sound), "WAV written and read");
        var other = AudioSystem.getAudioInputStream(new AudioFormat(8000, 16, 1, true, true), AudioSystem.getAudioInputStream(new ByteArrayInputStream(file.toByteArray())));
        ok(other.readAllBytes()[0] == sound[1], "WAV converted");
        System.out.println("LIBRARIES277_OK");
    }
}
