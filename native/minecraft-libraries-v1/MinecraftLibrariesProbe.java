import com.google.gson.*;
import com.google.common.collect.*;
import com.google.common.util.concurrent.*;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.logging.LogUtils;
import io.netty.buffer.*;
import it.unimi.dsi.fastutil.ints.*;
import org.apache.commons.codec.binary.Base64;
import org.apache.commons.codec.digest.DigestUtils;
import org.apache.commons.io.IOUtils;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.message.ParameterizedMessage;
import org.joml.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.TimeUnit;

/** Actual pinned Minecraft libraries, with bounded in-memory fixtures only.
 * No game JAR, authentication, remote service, native desktop library or socket.
 */
public final class MinecraftLibrariesProbe {
    public static int checks, passedMask;
    public static final String[] failureTypes = new String[8];
    interface Group { void run() throws Exception; }
    static void require(boolean value) {
        checks++;
        if (!value) throw new AssertionError("Minecraft library fixture");
    }
    static void group(int index, Group action) {
        try { action.run(); passedMask |= 1 << index; }
        catch (Throwable failure) {
            failureTypes[index] = failure.getClass().getName();
            if (Boolean.getBoolean("ps4java.library.hostDiagnostics")) failure.printStackTrace();
        }
    }
    static void gson() { GsonFixture.run(); }
    static final class GsonFixture {
    static void run() {
        Gson gson = new Gson();
        JsonObject value = JsonParser.parseString("{\"count\":42,\"name\":\"PS4 Java\",\"list\":[true,false]}").getAsJsonObject();
        require(value.get("count").getAsInt() == 42);
        require(value.getAsJsonArray("list").size() == 2);
        require(value.getAsJsonArray("list").get(0).getAsBoolean());
        require(JsonParser.parseString(gson.toJson(value)).equals(value));
        require(gson.fromJson("[1,2,3]", int[].class)[2] == 3);
        require(gson.fromJson(gson.toJson("\u03b1\n\""), String.class).equals("\u03b1\n\""));
    }
    }
    static void guava() throws Exception {
        ImmutableList<Integer> list = ImmutableList.of(3, 1, 3);
        require(ImmutableSet.copyOf(list).size() == 2);
        require(Ordering.<Integer>natural().sortedCopy(list).equals(Arrays.asList(1, 3, 3)));
        require(Range.closed(2, 8).intersection(Range.closed(5, 10)).equals(Range.closed(5, 8)));
        require(HashMultimap.create().isEmpty());
        SettableFuture<Integer> input = SettableFuture.create();
        ListenableFuture<Integer> output = Futures.transform(input, n -> n * 2, MoreExecutors.directExecutor());
        require(input.set(21));
        require(output.get(2, TimeUnit.SECONDS) == 42);
    }
    static void brigadier() throws Exception {
        CommandDispatcher<Object> dispatcher = new CommandDispatcher<>();
        dispatcher.register(MinecraftLibrariesProbe.<Object>command());
        require(dispatcher.execute("double 21", new Object()) == 42);
        require(dispatcher.parse("double 3", new Object()).getExceptions().isEmpty());
        require(dispatcher.getRoot().getChild("double") != null);
        try { dispatcher.execute("double invalid", new Object()); require(false); }
        catch (CommandSyntaxException expected) { require(expected.getCursor() >= 7); }
    }
    static <S> com.mojang.brigadier.builder.LiteralArgumentBuilder<S> command() {
        return com.mojang.brigadier.builder.LiteralArgumentBuilder.<S>literal("double")
            .then(com.mojang.brigadier.builder.RequiredArgumentBuilder.<S, Integer>argument("value", IntegerArgumentType.integer())
            .executes(context -> IntegerArgumentType.getInteger(context, "value") * 2));
    }
    static void fastutil() {
        Int2IntOpenHashMap map = new Int2IntOpenHashMap();
        map.defaultReturnValue(-1);
        for (int i = 0; i < 32; i++) map.put(i, i * i);
        require(map.size() == 32);
        require(map.get(7) == 49);
        require(map.get(90) == -1);
        require(map.remove(7) == 49 && !map.containsKey(7));
        int[] values = {7, 1, -2, 4};
        IntArrays.quickSort(values);
        require(Arrays.equals(values, new int[]{-2, 1, 4, 7}));
    }
    static void joml() {
        Matrix4f matrix = new Matrix4f().translation(2, 3, 4).scale(2);
        Vector3f result = matrix.transformPosition(new Vector3f(1, 2, 3));
        require(java.lang.Math.abs(result.x - 4) < 0.0001f);
        require(java.lang.Math.abs(result.y - 7) < 0.0001f);
        require(java.lang.Math.abs(result.z - 10) < 0.0001f);
        Vector3f original = new Matrix4f(matrix).invert().transformPosition(result);
        require(original.distance(new Vector3f(1, 2, 3)) < 0.0001f);
    }
    static void netty() {
        ByteBuf buffer = Unpooled.buffer(32, 32);
        try {
            buffer.writeInt(0x12345678).writeLong(0x0102030405060708L);
            require(buffer.readableBytes() == 12);
            require(ByteBufUtil.hexDump(buffer).equals("123456780102030405060708"));
            require(buffer.readInt() == 0x12345678);
            require(buffer.readLong() == 0x0102030405060708L);
            require(buffer.readableBytes() == 0 && buffer.refCnt() == 1);
        } finally { require(buffer.release()); }
        require(buffer.refCnt() == 0);
    }
    static void commons() throws Exception {
        byte[] value = {0, 1, 2, -1};
        require(Base64.encodeBase64String(value).equals("AAEC/w=="));
        require(Arrays.equals(Base64.decodeBase64("AAEC/w=="), value));
        require(DigestUtils.sha256Hex("abc").equals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
        require(Arrays.equals(IOUtils.toByteArray(new ByteArrayInputStream(value)), value));
        require(IOUtils.toString(new ByteArrayInputStream("PS4 Java".getBytes(StandardCharsets.UTF_8)), StandardCharsets.UTF_8).equals("PS4 Java"));
    }
    static void logging() {
        require(LogUtils.getLogger().getName().equals(MinecraftLibrariesProbe.class.getName()));
        require(LogManager.getLogger("ps4java.library.fixture").getName().equals("ps4java.library.fixture"));
        require(LogManager.getContext(false) != null);
        require(new ParameterizedMessage("PS4 {} {}", "Java", 42).getFormattedMessage().equals("PS4 Java 42"));
    }
    public static int run() {
        checks = passedMask = 0;
        Arrays.fill(failureTypes, "");
        group(0, MinecraftLibrariesProbe::gson);
        group(1, MinecraftLibrariesProbe::guava);
        group(2, MinecraftLibrariesProbe::brigadier);
        group(3, MinecraftLibrariesProbe::fastutil);
        group(4, MinecraftLibrariesProbe::joml);
        group(5, MinecraftLibrariesProbe::netty);
        group(6, MinecraftLibrariesProbe::commons);
        group(7, MinecraftLibrariesProbe::logging);
        try { LogManager.shutdown(); }
        catch (Throwable failure) { passedMask &= ~128; failureTypes[7] = failure.getClass().getName(); }
        return passedMask;
    }
    public static void main(String[] args) {
        int mask = run();
        System.out.println("LIBRARY_RESULT {\"passedMask\":" + mask + ",\"checks\":" + checks +
            ",\"failureTypes\":[\"" + String.join("\",\"", failureTypes) + "\"]}");
        if (mask != 255) System.exit(1);
    }
}
