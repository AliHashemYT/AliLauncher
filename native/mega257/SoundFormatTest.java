/* AliLauncher by AliHashemYT. Run Minecraft 26.3's own sound-format code against the
   source-built AudioFormat that 2.57 adds to the Java 25 image. */
import java.nio.file.*;
import java.util.Arrays;
import javax.sound.sampled.AudioFormat;
import com.mojang.blaze3d.audio.OpenAlUtil;

public class SoundFormatTest {
    public static void main(String[] args) throws Exception {
        for (var type : new Class<?>[]{AudioFormat.class, AudioFormat.Encoding.class}) {
            String file = type.getName().replace('.','/')+".class";
            try (var stream=type.getResourceAsStream("/"+file)) {
                if (!Arrays.equals(stream.readAllBytes(), Files.readAllBytes(Path.of(args[0],file)))) throw new AssertionError("not the built class: "+file);
            }
        }
        // JOrbisAudioStream builds exactly this: new AudioFormat(rate, 16, channels, true, false).
        int[][] cases = {{1, 0x1101}, {2, 0x1103}}; // AL_FORMAT_MONO16, AL_FORMAT_STEREO16
        for (int[] c : cases) {
            var format = new AudioFormat(44100f, 16, c[0], true, false);
            if (format.getChannels()!=c[0] || format.getSampleSizeInBits()!=16 || format.getSampleRate()!=44100f
                || format.getFrameSize()!=2*c[0] || !AudioFormat.Encoding.PCM_SIGNED.equals(format.getEncoding()))
                throw new AssertionError(format.toString());
            int al = invokeToOpenAl(format);
            if (al != c[1]) throw new AssertionError("OpenAL format "+al+" for "+format);
        }
        var u8 = new AudioFormat(AudioFormat.Encoding.PCM_UNSIGNED, 22050f, 8, 1, 1, 22050f, false);
        if (invokeToOpenAl(u8) != 0x1100) throw new AssertionError("mono8");
        System.out.println("Minecraft OpenAlUtil accepted source-built AudioFormat: mono16, stereo16, mono8.");
    }
    static int invokeToOpenAl(AudioFormat f) throws Exception {
        var m = OpenAlUtil.class.getDeclaredMethod("audioFormatToOpenAl", AudioFormat.class);
        m.setAccessible(true);
        return (int) m.invoke(null, f);
    }
}
