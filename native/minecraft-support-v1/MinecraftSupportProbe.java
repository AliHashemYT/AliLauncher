import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import com.google.gson.*;
import com.mojang.serialization.*;
import com.mojang.authlib.GameProfile;
import com.mojang.authlib.properties.Property;
import com.ibm.icu.lang.UCharacter;
import com.ibm.icu.text.Normalizer2;
import com.ibm.icu.text.NumberFormat;
import com.ibm.icu.util.ULocale;
import io.netty.buffer.*;
import io.netty.channel.embedded.EmbeddedChannel;
import io.netty.handler.codec.string.*;
import org.apache.commons.compress.compressors.gzip.*;
import org.apache.commons.compress.archivers.zip.*;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.utils.URIBuilder;
import org.apache.http.entity.ContentType;
import joptsimple.*;

/** Bounded in-memory support tests: no game content, network, files or native loaders. */
public final class MinecraftSupportProbe {
    public static int checks, passedMask;
    public static final String[] failureTypes = new String[6];
    interface Test { void run() throws Exception; }
    static void require(boolean condition) { if (!condition) throw new AssertionError(); checks++; }
    static void group(int bit, Test test) {
        try { test.run(); passedMask |= 1 << bit; }
        catch (Throwable failure) {
            failureTypes[bit] = failure.getClass().getName();
            if (Boolean.getBoolean("ps4java.support.hostDiagnostics")) failure.printStackTrace();
        }
    }
    static void data() {
        Dynamic<JsonElement> original = new Dynamic<>(JsonOps.INSTANCE,
                JsonParser.parseString("{\"level\":3,\"name\":\"world\"}"));
        Dynamic<JsonElement> changed = original.update("level", n -> original.createInt(n.asInt(0) + 1));
        require(original.get("level").asInt(-1) == 3);
        require(changed.get("level").asInt(-1) == 4);
        require(changed.get("name").asString("").equals("world"));
        require(Codec.intRange(0, 10).parse(JsonOps.INSTANCE, new JsonPrimitive(12)).error().isPresent());
        require(Codec.INT.listOf().parse(JsonOps.INSTANCE, JsonParser.parseString("[1,2,3]"))
                .result().orElseThrow().equals(Arrays.asList(1, 2, 3)));
    }
    static void unicode() {
        require(Normalizer2.getNFCInstance().normalize("A\u030A").equals("\u00C5"));
        require(Normalizer2.getNFDInstance().normalize("\u00C5").equals("A\u030A"));
        require(UCharacter.digit('\u0663') == 3);
        require(NumberFormat.getIntegerInstance(ULocale.US).format(12345).equals("12,345"));
        require(new String("PS4 \u2603".getBytes(StandardCharsets.UTF_8), StandardCharsets.UTF_8).equals("PS4 \u2603"));
    }
    static void profiles() {
        UUID id = UUID.fromString("00000000-0000-0000-0000-000000000001");
        GameProfile profile = new GameProfile(id, "Fixture");
        require(profile.getId().equals(id));
        require(profile.getName().equals("Fixture"));
        require(profile.isComplete());
        require(profile.equals(new GameProfile(id, "Fixture")));
        profile.getProperties().put("textures", new Property("textures", "fixture-only"));
        require(profile.getProperties().get("textures").size() == 1);
        require(!profile.getProperties().get("textures").iterator().next().hasSignature());
        require(!new GameProfile(null, "Fixture").isComplete());
    }
    static void compression() throws Exception {
        byte[] plain = "bounded save fixture \u2603".getBytes(StandardCharsets.UTF_8);
        ByteArrayOutputStream zipped = new ByteArrayOutputStream();
        try (GzipCompressorOutputStream stream = new GzipCompressorOutputStream(zipped)) { stream.write(plain); }
        require(zipped.size() > 18);
        try (GzipCompressorInputStream stream = new GzipCompressorInputStream(new ByteArrayInputStream(zipped.toByteArray()))) {
            require(Arrays.equals(stream.readAllBytes(), plain));
        }
        ByteArrayOutputStream archive = new ByteArrayOutputStream();
        try (ZipArchiveOutputStream stream = new ZipArchiveOutputStream(archive)) {
            ZipArchiveEntry entry = new ZipArchiveEntry("config/settings.txt");
            entry.setSize(plain.length); stream.putArchiveEntry(entry); stream.write(plain); stream.closeArchiveEntry();
        }
        try (ZipArchiveInputStream stream = new ZipArchiveInputStream(new ByteArrayInputStream(archive.toByteArray()))) {
            ZipArchiveEntry entry = stream.getNextZipEntry();
            require(entry != null && entry.getName().equals("config/settings.txt"));
            require(Arrays.equals(stream.readAllBytes(), plain));
            require(stream.getNextZipEntry() == null);
        }
        boolean rejected = false;
        try (GzipCompressorInputStream ignored = new GzipCompressorInputStream(new ByteArrayInputStream(new byte[16]))) {}
        catch (IOException expected) { rejected = true; }
        require(rejected);
    }
    static void channels() {
        EmbeddedChannel channel = new EmbeddedChannel(new StringDecoder(StandardCharsets.UTF_8), new StringEncoder(StandardCharsets.UTF_8));
        try {
            ByteBuf input = Unpooled.copiedBuffer("PS4 \u2603", StandardCharsets.UTF_8);
            require(channel.writeInbound(input));
            require("PS4 \u2603".equals(channel.readInbound()));
            require(input.refCnt() == 0);
            require(channel.writeOutbound("Java \u2603"));
            ByteBuf output = channel.readOutbound();
            try { require(output.toString(StandardCharsets.UTF_8).equals("Java \u2603")); }
            finally { require(output.release()); }
        } finally { channel.finishAndReleaseAll(); }
        require(!channel.isOpen());
    }
    static void configuration() throws Exception {
        OptionParser parser = new OptionParser();
        parser.accepts("width").withRequiredArg().ofType(Integer.class);
        require(parser.parse("--width", "640").valueOf("width").equals(640));
        require(StringUtils.isBlank(" \t"));
        require(StringUtils.join(new String[]{"base", "profile"}, '/').equals("base/profile"));
        require(new URIBuilder("https://example.invalid/path?x=1").addParameter("name", "snow \u2603")
                .build().toASCIIString().contains("name=snow+%E2%98%83"));
        require(ContentType.parse("text/plain; charset=UTF-8").getCharset().equals(StandardCharsets.UTF_8));
    }
    public static int run() {
        checks = passedMask = 0; Arrays.fill(failureTypes, "");
        group(0, MinecraftSupportProbe::data); group(1, MinecraftSupportProbe::unicode);
        group(2, MinecraftSupportProbe::profiles); group(3, MinecraftSupportProbe::compression);
        group(4, MinecraftSupportProbe::channels); group(5, MinecraftSupportProbe::configuration);
        try { org.apache.logging.log4j.LogManager.shutdown(); }
        catch (Throwable failure) { passedMask &= ~16; failureTypes[4] = failure.getClass().getName(); }
        return passedMask;
    }
    public static void main(String[] args) {
        int result = run();
        System.out.println("SUPPORT_RESULT {\"passedMask\":" + result + ",\"checks\":" + checks +
                ",\"failureTypes\":[\"" + String.join("\",\"", failureTypes) + "\"]}");
        if (result != 63) System.exit(1);
    }
}
