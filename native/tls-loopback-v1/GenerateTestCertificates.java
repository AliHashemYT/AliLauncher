import java.math.BigInteger;
import java.nio.file.*;
import java.security.*;
import java.security.cert.X509Certificate;
import java.security.spec.ECGenParameterSpec;
import java.security.spec.NamedParameterSpec;
import java.time.Instant;
import java.util.Date;
import java.util.Vector;
import sun.security.util.ObjectIdentifier;
import sun.security.x509.*;

/** Deterministic PUBLIC TEST identity. Never use these keys or roots for real services. */
public final class GenerateTestCertificates {
    private static SecureRandom testRandom(int tag) throws Exception {
        SecureRandom random = SecureRandom.getInstance("SHA1PRNG", "SUN");
        byte[] seed = "PS4 JAVA PUBLIC TLS TEST FIXTURE - NOT A SECRET".getBytes("US-ASCII");
        seed[0] = (byte)tag; random.setSeed(seed); return random;
    }
    private static Date date(String value) { return Date.from(Instant.parse(value)); }
    private static X509Certificate certificate(KeyPair subject, X500Name name,
            X500Name issuer, PrivateKey signingKey, int serial, boolean ca, boolean expired) throws Exception {
        X509CertInfo info = new X509CertInfo();
        info.set(X509CertInfo.VERSION, new CertificateVersion(CertificateVersion.V3));
        info.set(X509CertInfo.SERIAL_NUMBER, new CertificateSerialNumber(BigInteger.valueOf(serial)));
        info.set(X509CertInfo.SUBJECT, name); info.set(X509CertInfo.ISSUER, issuer);
        info.set(X509CertInfo.KEY, new CertificateX509Key(subject.getPublic()));
        info.set(X509CertInfo.VALIDITY, new CertificateValidity(date(expired ? "2000-01-01T00:00:00Z" : "2010-01-01T00:00:00Z"), date(expired ? "2001-01-01T00:00:00Z" : "2099-01-01T00:00:00Z")));
        info.set(X509CertInfo.ALGORITHM_ID, new CertificateAlgorithmId(AlgorithmId.get("Ed25519")));
        CertificateExtensions extensions = new CertificateExtensions();
        extensions.set(BasicConstraintsExtension.NAME, new BasicConstraintsExtension(true, ca, ca ? 1 : -1));
        boolean[] usage = new boolean[9]; usage[ca ? 5 : 0] = true;
        if (ca) usage[6] = true;
        extensions.set(KeyUsageExtension.NAME, new KeyUsageExtension(usage));
        if (!ca) {
            GeneralNames names = new GeneralNames(); names.add(new GeneralName(new DNSName("ps4java-tls.test")));
            extensions.set(SubjectAlternativeNameExtension.NAME, new SubjectAlternativeNameExtension(false, names));
            Vector<ObjectIdentifier> purposes = new Vector<>(); purposes.add(ObjectIdentifier.of("1.3.6.1.5.5.7.3.1"));
            extensions.set(ExtendedKeyUsageExtension.NAME, new ExtendedKeyUsageExtension(false, purposes));
        }
        info.set(X509CertInfo.EXTENSIONS, extensions);
        X509CertImpl cert = new X509CertImpl(info); cert.sign(signingKey, "Ed25519"); return cert;
    }
    public static void main(String[] args) throws Exception {
        Path output = Path.of(args[0]); Files.createDirectories(output);
        KeyPairGenerator ed = KeyPairGenerator.getInstance("Ed25519", "SunEC");
        ed.initialize(NamedParameterSpec.ED25519, testRandom(1)); KeyPair root = ed.generateKeyPair();
        ed.initialize(NamedParameterSpec.ED25519, testRandom(2)); KeyPair other = ed.generateKeyPair();
        KeyPairGenerator ec = KeyPairGenerator.getInstance("EC", "SunEC");
        ec.initialize(new ECGenParameterSpec("secp256r1"), testRandom(3)); KeyPair leaf = ec.generateKeyPair();
        X500Name rootName = new X500Name("CN=PS4 JAVA PUBLIC TEST ROOT - NOT FOR LIVE USE");
        X500Name otherName = new X500Name("CN=PS4 JAVA UNRELATED PUBLIC TEST ROOT");
        X500Name leafName = new X500Name("CN=ps4java-tls.test");
        X509Certificate ca = certificate(root, rootName, rootName, root.getPrivate(), 1, true, false);
        X509Certificate bad = certificate(other, otherName, otherName, other.getPrivate(), 2, true, false);
        X509Certificate valid = certificate(leaf, leafName, rootName, root.getPrivate(), 10, false, false);
        X509Certificate expired = certificate(leaf, leafName, rootName, root.getPrivate(), 11, false, true);
        ca.verify(root.getPublic()); valid.verify(root.getPublic()); expired.verify(root.getPublic());
        Files.write(output.resolve("test-root.der"), ca.getEncoded());
        Files.write(output.resolve("unrelated-test-root.der"), bad.getEncoded());
        Files.write(output.resolve("test-server.der"), valid.getEncoded());
        Files.write(output.resolve("expired-test-server.der"), expired.getEncoded());
        Files.write(output.resolve("PUBLIC-TEST-SERVER-KEY.pk8"), leaf.getPrivate().getEncoded());
        System.out.println("PUBLIC_TEST_FIXTURES 5");
    }
}
