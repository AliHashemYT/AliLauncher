import java.security.KeyStore;
import java.security.Policy;
import java.security.Security;
import java.util.Arrays;
import java.util.HexFormat;
import javax.crypto.Cipher;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import javax.net.ssl.TrustManager;
import javax.net.ssl.TrustManagerFactory;
import javax.net.ssl.X509TrustManager;

/** Host-only data-file audit: no network or generation of keys/entropy. */
public final class RuntimeDataProbe {
    static int checks;
    static void require(boolean value) { if (!value) throw new AssertionError(); checks++; }
    static byte[] hex(String value) { return HexFormat.of().parseHex(value); }
    static void crypto() throws Exception {
        require(Security.getProperty("crypto.policy").equals("unlimited"));
        require(Cipher.getMaxAllowedKeyLength("AES") >= 256);
        SecretKeySpec key = new SecretKeySpec(hex("000102030405060708090a0b0c0d0e0f"), "AES");
        byte[] plain = hex("00112233445566778899aabbccddeeff");
        Cipher aes = Cipher.getInstance("AES/ECB/NoPadding");
        require(aes.getProvider().getName().equals("SunJCE"));
        aes.init(Cipher.ENCRYPT_MODE, key);
        byte[] encrypted = aes.doFinal(plain);
        require(Arrays.equals(encrypted, hex("69c4e0d86a7b0430d8cdb78070b4c55a")));
        aes.init(Cipher.DECRYPT_MODE, key);
        require(Arrays.equals(aes.doFinal(encrypted), plain));
        Cipher cfb = Cipher.getInstance("AES/CFB8/NoPadding");
        IvParameterSpec fixedFixtureIv = new IvParameterSpec(new byte[16]);
        cfb.init(Cipher.ENCRYPT_MODE, key, fixedFixtureIv);
        byte[] cfbEncrypted = cfb.doFinal(plain);
        require(!Arrays.equals(cfbEncrypted, plain));
        cfb.init(Cipher.DECRYPT_MODE, key, fixedFixtureIv);
        require(Arrays.equals(cfb.doFinal(cfbEncrypted), plain));
        // Fixed key/IV are public test fixtures, never a production entropy path.
    }
    @SuppressWarnings("removal")
    static void policy() {
        require(Policy.getPolicy() != null);
    }
    static int trust() throws Exception {
        TrustManagerFactory factory = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
        factory.init((KeyStore) null);
        int issuers = -1;
        for (TrustManager manager : factory.getTrustManagers()) {
            if (manager instanceof X509TrustManager) {
                require(issuers == -1);
                issuers = ((X509TrustManager) manager).getAcceptedIssuers().length;
            }
        }
        require(issuers >= 0);
        return issuers;
    }
    public static void main(String[] args) {
        int issuers = -1;
        try {
            switch (args[0]) {
                case "crypto": crypto(); break;
                case "policy": policy(); break;
                case "trust": issuers = trust(); break;
                default: throw new IllegalArgumentException();
            }
            System.out.println("RUNTIME_DATA_RESULT {\"mode\":\"" + args[0] + "\",\"checks\":" + checks + ",\"acceptedIssuers\":" + issuers + "}");
        } catch (Throwable failure) {
            failure.printStackTrace();
            System.exit(1);
        }
    }
}
