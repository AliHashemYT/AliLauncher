import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.UnknownHostException;
import java.security.SecureRandom;
import java.util.Arrays;

/** Operational prerequisites, not a TLS/entropy-strength or authenticated game test. */
public final class NetworkPrerequisitesProbe {
    private static final String HOST = "piston-meta.mojang.com";
    private static void check(boolean condition) {
        if (!condition) throw new IllegalStateException("Network prerequisite check");
    }
    public static int dns() throws Exception {
        int checks = 0;
        InetAddress loopback = InetAddress.getByName("127.0.0.1");
        check(Arrays.equals(loopback.getAddress(), new byte[] {127,0,0,1})); ++checks;
        check(loopback.isLoopbackAddress() && loopback.getHostAddress().equals("127.0.0.1")); ++checks;
        InetAddress[] addresses = InetAddress.getAllByName(HOST);
        check(addresses.length > 0 && addresses.length <= 64); ++checks;
        boolean valid = true, ipv4 = false;
        for (InetAddress address : addresses) {
            valid &= address != null && !address.isAnyLocalAddress()
                && !address.isLoopbackAddress() && !address.isMulticastAddress()
                && (address.getAddress().length == 4 || address.getAddress().length == 16);
            ipv4 |= address instanceof Inet4Address;
        }
        check(valid); ++checks;
        check(ipv4); ++checks;
        check(InetAddress.getByAddress(addresses[0].getAddress()).equals(addresses[0])); ++checks;
        boolean rejected = false;
        try { InetAddress.getAllByName("invalid\u0000host"); }
        catch (UnknownHostException expected) { rejected = true; }
        check(rejected); ++checks;
        check(InetAddress.getByName("127.0.0.1").equals(loopback)); ++checks;
        return checks;
    }
    private static boolean changed(byte[] data, byte marker) {
        for (byte value : data) if (value != marker) return true;
        return false;
    }
    public static int entropy() throws Exception {
        int checks = 0;
        // An explicit provider/algorithm prevents fallback to default/jitter
        // seeding. Availability and output tests are not cryptographic proof.
        SecureRandom random = SecureRandom.getInstance("NativePRNGNonBlocking", "SUN");
        check(random.getAlgorithm().equals("NativePRNGNonBlocking")); ++checks;
        check(random.getProvider().getName().equals("SUN")); ++checks;
        byte[] first = new byte[64], second = new byte[64], after = new byte[64];
        byte[] seed = null;
        try {
            random.nextBytes(new byte[0]); ++checks;
            Arrays.fill(first, (byte)0xa5); random.nextBytes(first);
            check(changed(first, (byte)0xa5)); ++checks;
            Arrays.fill(second, (byte)0x5a); random.nextBytes(second);
            check(changed(second, (byte)0x5a)); ++checks;
            check(!Arrays.equals(first, second)); ++checks;
            seed = random.generateSeed(32);
            check(seed.length == 32); ++checks;
            check(changed(seed, (byte)0)); ++checks;
            check(random.generateSeed(0).length == 0); ++checks;
            boolean rejected = false;
            try { random.generateSeed(-1); }
            catch (IllegalArgumentException expected) { rejected = true; }
            check(rejected); ++checks;
            rejected = false;
            try { random.nextBytes(null); }
            catch (NullPointerException expected) { rejected = true; }
            check(rejected); ++checks;
            Arrays.fill(after, (byte)0xa5); random.nextBytes(after);
            check(changed(after, (byte)0xa5)); ++checks;
            return checks;
        } finally {
            Arrays.fill(first, (byte)0); Arrays.fill(second, (byte)0);
            Arrays.fill(after, (byte)0);
            if (seed != null) Arrays.fill(seed, (byte)0);
        }
    }
    public static void main(String[] args) throws Exception {
        if (args.length != 1) throw new IllegalArgumentException("One group required");
        int count = args[0].equals("dns") ? dns() : entropy();
        System.out.println("NETWORK_PREREQUISITE_RESULT " + args[0] + " " + count);
    }
}
