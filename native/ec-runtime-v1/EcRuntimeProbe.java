import java.security.*;
import java.security.spec.*;
import java.util.Arrays;
import javax.crypto.KeyAgreement;

/** Bounded functional EC probe. No network, credentials, secret logging or entropy-strength claim. */
public final class EcRuntimeProbe {
    private static int checks;
    private static void check(boolean condition) {
        if (!condition) throw new IllegalStateException("EC provider reference");
        ++checks;
    }
    private static byte[] agree(String algorithm, KeyPair own, KeyPair peer) throws Exception {
        KeyAgreement agreement = KeyAgreement.getInstance(algorithm, "SunEC");
        agreement.init(own.getPrivate()); agreement.doPhase(peer.getPublic(), true);
        return agreement.generateSecret();
    }
    public static int run() throws Exception {
        // No fallback: missing target provider is an explicit probe failure.
        return exercise(SecureRandom.getInstance("NativePRNGNonBlocking", "SUN"), "NativePRNGNonBlocking");
    }
    static int exercise(SecureRandom random, String expectedAlgorithm) throws Exception {
        checks = 0;
        Provider provider = Security.getProvider("SunEC");
        check(provider != null);
        check(provider.getClass().getModule().getName().equals("jdk.crypto.ec"));
        check(provider.getClass().getClassLoader() == ClassLoader.getPlatformClassLoader());
        check(ModuleLayer.boot().findModule("jdk.crypto.ec").isPresent());
        check(random.getAlgorithm().equals(expectedAlgorithm));
        check(random.getProvider().getName().equals("SUN"));
        KeyPairGenerator ec = KeyPairGenerator.getInstance("EC", provider);
        check(ec.getProvider() == provider);
        ec.initialize(new ECGenParameterSpec("secp256r1"), random);
        KeyPair a = ec.generateKeyPair(), b = ec.generateKeyPair();
        check(a.getPublic().getAlgorithm().equals("EC"));
        byte[] ab = agree("ECDH", a, b), ba = agree("ECDH", b, a);
        check(ab.length == 32); check(Arrays.equals(ab, ba));
        check(!Arrays.equals(ab, new byte[32]));
        Arrays.fill(ab, (byte)0); Arrays.fill(ba, (byte)0);
        KeyFactory factory = KeyFactory.getInstance("EC", provider);
        check(factory.generatePublic(new X509EncodedKeySpec(a.getPublic().getEncoded())).equals(a.getPublic()));
        check(factory.generatePrivate(new PKCS8EncodedKeySpec(a.getPrivate().getEncoded())).equals(a.getPrivate()));
        boolean rejected = false;
        try { factory.generatePublic(new X509EncodedKeySpec(new byte[16])); }
        catch (InvalidKeySpecException expected) { rejected = true; }
        check(rejected);
        byte[] message = new byte[] {1, 4, 8, 16, 32};
        Signature ecdsa = Signature.getInstance("SHA256withECDSA", provider);
        ecdsa.initSign(a.getPrivate(), random); ecdsa.update(message);
        byte[] signature = ecdsa.sign(); check(signature.length > 0);
        ecdsa.initVerify(a.getPublic()); ecdsa.update(message); check(ecdsa.verify(signature));
        ecdsa.initVerify(b.getPublic()); ecdsa.update(message); check(!ecdsa.verify(signature));
        ecdsa.initVerify(a.getPublic()); ecdsa.update(new byte[] {9}); check(!ecdsa.verify(signature));
        rejected = false;
        try { ec.initialize(new ECGenParameterSpec("PS4-Java-Unknown-Curve"), random); }
        catch (InvalidAlgorithmParameterException expected) { rejected = true; }
        check(rejected);
        KeyPairGenerator xdh = KeyPairGenerator.getInstance("X25519", provider);
        xdh.initialize(NamedParameterSpec.X25519, random);
        KeyPair x = xdh.generateKeyPair(), y = xdh.generateKeyPair();
        byte[] xy = agree("X25519", x, y), yx = agree("X25519", y, x);
        check(xy.length == 32); check(Arrays.equals(xy, yx));
        check(!Arrays.equals(xy, new byte[32]));
        Arrays.fill(xy, (byte)0); Arrays.fill(yx, (byte)0);
        KeyFactory xf = KeyFactory.getInstance("XDH", provider);
        check(xf.generatePublic(new X509EncodedKeySpec(x.getPublic().getEncoded())).equals(x.getPublic()));
        KeyPairGenerator ed = KeyPairGenerator.getInstance("Ed25519", provider);
        ed.initialize(NamedParameterSpec.ED25519, random); KeyPair e = ed.generateKeyPair();
        Signature eddsa = Signature.getInstance("Ed25519", provider);
        eddsa.initSign(e.getPrivate(), random); eddsa.update(message);
        byte[] edSignature = eddsa.sign(); check(edSignature.length == 64);
        eddsa.initVerify(e.getPublic()); eddsa.update(message); check(eddsa.verify(edSignature));
        eddsa.initVerify(e.getPublic()); eddsa.update(new byte[] {9}); check(!eddsa.verify(edSignature));
        return checks;
    }
}
