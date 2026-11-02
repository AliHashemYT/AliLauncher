import java.util.HashMap;
import java.util.Map;
import javax.sound.sampled.AudioFormat;

/** Pure format metadata exercised by Minecraft's OpenAL/Ogg paths; no audio device. */
public final class AudioFormatRuntimeProbe {
    private static int checks;
    private static void check(boolean value) {
        if (!value) throw new AssertionError("Audio format check " + (checks + 1));
        checks++;
    }
    public static int run() {
        checks = 0;
        AudioFormat stereo = new AudioFormat(48000f, 16, 2, true, false);
        check(stereo.getSampleRate() == 48000f);
        check(stereo.getSampleSizeInBits() == 16);
        check(stereo.getChannels() == 2);
        check(stereo.getFrameSize() == 4);
        check(stereo.getFrameRate() == 48000f);
        check(!stereo.isBigEndian());
        check(stereo.getEncoding().equals(AudioFormat.Encoding.PCM_SIGNED));
        check(stereo.properties().isEmpty());
        AudioFormat mono = new AudioFormat(22050f, 8, 1, false, false);
        check(mono.getEncoding().equals(AudioFormat.Encoding.PCM_UNSIGNED));
        check(mono.getFrameSize() == 1);
        check(mono.getChannels() == 1);
        check(new AudioFormat(48000f, 16, -1, true, false).getFrameSize() == -1);
        check(new AudioFormat(48000f, -1, 2, true, false).getFrameSize() == -1);
        check(stereo.matches(new AudioFormat(48000f, 16, 2, true, false)));
        check(!stereo.matches(new AudioFormat(44100f, 16, 2, true, false)));
        check(stereo.matches(new AudioFormat(AudioFormat.Encoding.PCM_SIGNED, -1f, -1, -1, -1, -1f, false)));
        check(!stereo.matches(new AudioFormat(48000f, 16, 2, true, true)));
        check(new AudioFormat(48000f, 8, 2, true, false).matches(new AudioFormat(48000f, 8, 2, true, true)));
        Map<String,Object> properties = new HashMap<>(); properties.put("source", "original");
        AudioFormat decorated = new AudioFormat(AudioFormat.Encoding.PCM_SIGNED, 48000f, 16, 2, 4, 48000f, false, properties);
        check("original".equals(decorated.getProperty("source")));
        properties.put("source", "changed");
        check("original".equals(decorated.getProperty("source")));
        boolean readOnly = false;
        try { decorated.properties().put("extra", 1); } catch (UnsupportedOperationException expected) { readOnly = true; }
        check(readOnly);
        check(decorated.properties().size() == 1);
        AudioFormat.Encoding equivalent = new AudioFormat.Encoding("PCM_SIGNED");
        check(AudioFormat.Encoding.PCM_SIGNED.equals(equivalent));
        check(AudioFormat.Encoding.PCM_SIGNED.hashCode() == equivalent.hashCode());
        check(!AudioFormat.Encoding.PCM_SIGNED.equals(AudioFormat.Encoding.PCM_UNSIGNED));
        check(!AudioFormat.Encoding.PCM_SIGNED.equals(null));
        check(stereo.matches(decorated));
        check(stereo.toString().contains("48000"));
        check(stereo.toString().contains("16 bit"));
        check(new AudioFormat(-1f, -1, -1, true, false).toString().contains("unknown"));
        check("custom".equals(new AudioFormat.Encoding("custom").toString()));
        check(decorated.getProperty("absent") == null);
        return checks;
    }
    public static void main(String[] args) {
        int result = run();
        if (result != 32) throw new AssertionError("Unexpected check count " + result);
        System.out.println("AUDIO_FORMAT_RESULT " + result);
    }
}
