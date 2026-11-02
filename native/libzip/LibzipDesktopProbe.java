/* Desktop execution fixture; never packaged as a PS4 bootstrap probe. */
import java.nio.ByteBuffer;
import java.io.File;
import java.net.URLClassLoader;
import java.util.Arrays;
import java.util.zip.Adler32;
import java.util.zip.CRC32;
import java.util.zip.Checksum;
import java.util.zip.DataFormatException;
import java.util.zip.Deflater;
import java.util.zip.Inflater;
import java.util.zip.ZipFile;

class LibzipDesktopProbe {
    private static final byte[] PAYLOAD = new byte[4096];
    private static final byte[] DICTIONARY = new byte[257];
    static {
        for (int i = 0; i < PAYLOAD.length; i++) PAYLOAD[i] = (byte)((i * 19) ^ (i >>> 3));
        for (int i = 0; i < DICTIONARY.length; i++) DICTIONARY[i] = (byte)(i * 31 + 7);
    }
    private static void require(boolean value, String message) {
        if (!value) throw new AssertionError(message);
    }
    private static ByteBuffer buffer(byte[] bytes, boolean direct) {
        ByteBuffer result = direct ? ByteBuffer.allocateDirect(bytes.length + 5) : ByteBuffer.allocate(bytes.length + 5);
        result.position(5); result.put(bytes); result.flip(); result.position(5);
        return result;
    }
    private static byte[] contents(ByteBuffer buffer) {
        byte[] bytes = new byte[buffer.position()]; buffer.flip(); buffer.get(bytes); return bytes;
    }
    private static long referenceChecksum(boolean crc) {
        long value = crc ? 0xffffffffL : 1;
        int a = 1, b = 0;
        for (byte datum : PAYLOAD) {
            if (crc) {
                value ^= datum & 255;
                for (int bit = 0; bit < 8; bit++) value = (value >>> 1) ^ ((value & 1) == 0 ? 0 : 0xedb88320L);
            } else { a = (a + (datum & 255)) % 65521; b = (b + a) % 65521; }
        }
        return crc ? value ^ 0xffffffffL : ((long)b << 16) | a;
    }
    private static void checksum(boolean crc) {
        Checksum value = crc ? new CRC32() : new Adler32();
        for (byte datum : PAYLOAD) value.update(datum & 255);
        require(value.getValue() == referenceChecksum(crc), "Single-byte checksum");
        value.reset(); value.update(PAYLOAD, 0, PAYLOAD.length);
        require(value.getValue() == referenceChecksum(crc), "Array checksum");
        value.reset(); ByteBuffer direct = buffer(PAYLOAD, true); value.update(direct);
        require(!direct.hasRemaining() && value.getValue() == referenceChecksum(crc), "Direct checksum and position");
    }
    private static byte[] compress(Deflater deflater, boolean directInput, boolean directOutput) {
        deflater.setInput(buffer(PAYLOAD, directInput)); deflater.finish();
        ByteBuffer output = directOutput ? ByteBuffer.allocateDirect(8192) : ByteBuffer.allocate(8192);
        for (int attempt = 0; !deflater.finished() && attempt < 20; attempt++) deflater.deflate(output);
        require(deflater.finished() && deflater.getBytesRead() == PAYLOAD.length, "Bounded compression completion");
        deflater.getAdler();
        return contents(output);
    }
    private static void inflate(Inflater inflater, byte[] encoded, boolean directInput, boolean directOutput,
                                int dictionary) throws DataFormatException {
        inflater.setInput(buffer(encoded, directInput));
        ByteBuffer output = directOutput ? ByteBuffer.allocateDirect(8192) : ByteBuffer.allocate(8192);
        for (int attempt = 0; !inflater.finished() && attempt < 20; attempt++) {
            inflater.inflate(output);
            if (inflater.needsDictionary()) {
                inflater.getAdler();
                require(dictionary != 0, "Unexpected dictionary request");
                if (dictionary == 1) inflater.setDictionary(DICTIONARY);
                else inflater.setDictionary(buffer(DICTIONARY, true));
            }
        }
        require(inflater.finished() && inflater.getRemaining() == 0 && inflater.getBytesWritten() == PAYLOAD.length,
                "Bounded decompression completion");
        require(Arrays.equals(contents(output), PAYLOAD), "Decompressed payload bytes");
        inflater.getAdler();
    }
    private static void roundTrip(boolean nowrap, boolean directInput, boolean directOutput, int dictionary) throws Exception {
        Deflater deflater = new Deflater(6, nowrap);
        Inflater inflater = new Inflater(nowrap);
        try {
            if (dictionary == 1) deflater.setDictionary(DICTIONARY);
            else if (dictionary == 2) deflater.setDictionary(buffer(DICTIONARY, true));
            byte[] encoded = compress(deflater, directInput, directOutput);
            inflate(inflater, encoded, directInput, directOutput, dictionary);
            deflater.reset(); inflater.reset();
            // Change parameters through the real deflateParams branch after reset.
            deflater.setLevel(1); deflater.setStrategy(Deflater.FILTERED);
            encoded = compress(deflater, directInput, directOutput);
            inflate(inflater, encoded, directInput, directOutput, 0);
        } finally { deflater.end(); inflater.end(); }
        // Java cleaner ownership must make explicit repeated end harmless.
        deflater.end(); inflater.end();
        boolean rejected = false;
        try { deflater.getAdler(); } catch (NullPointerException expected) { rejected = true; }
        require(rejected, "Closed Deflater rejected");
        rejected = false;
        try { inflater.getAdler(); } catch (NullPointerException expected) { rejected = true; }
        require(rejected, "Closed Inflater rejected");
    }
    private static void malformed() throws Exception {
        Inflater inflater = new Inflater();
        try {
            inflater.setInput(new byte[] {120, (byte)156, (byte)255, (byte)255, (byte)255, 0, 17});
            boolean rejected = false;
            try { inflater.inflate(new byte[4096]); } catch (DataFormatException expected) { rejected = true; }
            require(rejected, "Malformed stream raised actual DataFormatException");
        } finally { inflater.end(); }
    }
    private static void truncated() throws Exception {
        Deflater deflater = new Deflater(); Inflater inflater = new Inflater();
        try {
            byte[] encoded = compress(deflater, false, false);
            inflater.setInput(Arrays.copyOf(encoded, encoded.length - 3));
            byte[] output = new byte[8192];
            for (int attempt = 0; attempt < 20 && !inflater.needsInput() && !inflater.finished(); attempt++) inflater.inflate(output);
            require(!inflater.finished() && inflater.needsInput(), "Truncated stream never became finished");
        } finally { deflater.end(); inflater.end(); }
    }
    private static void wrongDictionary() throws Exception {
        Deflater deflater = new Deflater(); Inflater inflater = new Inflater();
        try {
            deflater.setDictionary(DICTIONARY); byte[] encoded = compress(deflater, false, false);
            inflater.setInput(encoded); inflater.inflate(new byte[8192]);
            require(inflater.needsDictionary(), "Dictionary request observed");
            boolean rejected = false;
            try { inflater.setDictionary(new byte[] {9, 8, 7}); } catch (IllegalArgumentException expected) { rejected = true; }
            require(rejected, "Wrong dictionary raised actual IllegalArgumentException");
        } finally { deflater.end(); inflater.end(); }
    }
    public static int run(String jar) throws Exception {
        checksum(false); checksum(true);
        for (int combination = 0; combination < 4; combination++) {
            roundTrip(false, (combination & 1) != 0, (combination & 2) != 0, 0);
            roundTrip(true, (combination & 1) != 0, (combination & 2) != 0, 0);
        }
        roundTrip(false, false, false, 1); roundTrip(false, true, true, 2);
        malformed(); truncated(); wrongDictionary();
        try (ZipFile zip = new ZipFile(jar)) {
            require(Arrays.equals(zip.getInputStream(zip.getEntry("payload.bin")).readAllBytes(), PAYLOAD), "Java compressed ZIP entry");
            require(zip.getEntry("absent.bin") == null, "Missing Java ZIP entry");
        }
        try (URLClassLoader loader = new URLClassLoader(new java.net.URL[] {new File(jar).toURI().toURL()}, null)) {
            Class<?> loaded = loader.loadClass("LibzipClasspathPayload");
            require(((Integer)loaded.getMethod("value").invoke(null)) == 1281729, "Compressed classpath class execution");
        }
        return 17;
    }
}
