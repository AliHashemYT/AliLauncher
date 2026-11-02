import java.security.MessageDigest;

/** Exercise provider initialization with the staged runtime's conf directory. */
public final class DigestHomeProbe {
    public static void main(String[] args) throws Exception {
        byte[] actual=MessageDigest.getInstance("SHA-256").digest(new byte[]{97,98,99});
        StringBuilder value=new StringBuilder();
        for(byte b:actual){value.append("0123456789abcdef".charAt((b&255)>>>4));value.append("0123456789abcdef".charAt(b&15));}
        if(!value.toString().equals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"))throw new AssertionError("SHA-256 vector");
        System.out.println("DIGEST_HOME_PASS "+MessageDigest.getInstance("SHA-256").getProvider().getName());
    }
}
