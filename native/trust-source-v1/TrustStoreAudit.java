import java.io.*;
import java.nio.file.*;
import java.security.*;
import java.security.cert.*;
import java.time.Instant;
import java.util.*;

/** Source inventory and integrity checks only; not a trust-policy approval. */
public final class TrustStoreAudit {
    static KeyStore load(Path path,char[] password) throws Exception {
        KeyStore store=KeyStore.getInstance("JKS");
        try(InputStream input=Files.newInputStream(path)){store.load(input,password);}
        return store;
    }
    public static void main(String[] args) throws Exception {
        Path source=Path.of(args[0]),storePath=Path.of(args[1]);
        KeyStore store=load(storePath,"changeit".toCharArray());
        CertificateFactory factory=CertificateFactory.getInstance("X.509");
        List<String> expected;
        try(var files=Files.list(source)) {
            expected=files.map(path->path.getFileName().toString()).filter(name->!name.equals("README")&&!name.startsWith(".")).sorted().toList();
        }
        Set<String> aliases=new HashSet<>(Collections.list(store.aliases()));
        if(aliases.size()!=expected.size())throw new AssertionError("alias count");
        Instant now=Instant.parse(args[2]);int expired=0,notYetValid=0;List<String> stale=new ArrayList<>();
        for(String name:expected) {
            if(!name.matches("[A-Za-z0-9._-]+"))throw new AssertionError("source name");
            String alias=name+" [jdk]";X509Certificate certificate;
            try(InputStream input=Files.newInputStream(source.resolve(name))){certificate=(X509Certificate)factory.generateCertificate(input);}
            if(!aliases.remove(alias)||!store.isCertificateEntry(alias)||store.isKeyEntry(alias)||!Arrays.equals(certificate.getEncoded(),store.getCertificate(alias).getEncoded()))throw new AssertionError("certificate bytes");
            if(!store.getCreationDate(alias).equals(certificate.getNotBefore()))throw new AssertionError("creation date");
            if(certificate.getNotAfter().toInstant().isBefore(now)){expired++;stale.add(name);}
            if(certificate.getNotBefore().toInstant().isAfter(now))notYetValid++;
        }
        if(!aliases.isEmpty())throw new AssertionError("extra alias");
        boolean wrongPassword=false,tampered=false;
        try{load(storePath,"wrong-test-password".toCharArray());}catch(IOException expectedFailure){wrongPassword=true;}
        byte[] bytes=Files.readAllBytes(storePath);bytes[bytes.length-1]^=1;
        try{KeyStore altered=KeyStore.getInstance("JKS");altered.load(new ByteArrayInputStream(bytes),"changeit".toCharArray());}
        catch(IOException expectedFailure){tampered=true;}
        if(!wrongPassword||!tampered)throw new AssertionError("integrity rejection");
        String expiredJson=stale.stream().map(name->"\""+name+"\"").reduce((a,b)->a+","+b).orElse("");
        System.out.println("{\"sourceCertificates\":"+expected.size()+",\"allDerAndAliasesMatched\":true,\"onlyCertificateEntries\":true,\"sourceNotBeforeCreationDatesMatched\":true,\"wrongPasswordRejected\":true,\"tamperedDigestRejected\":true,\"expiredAtReviewTime\":"+expired+",\"notYetValidAtReviewTime\":"+notYetValid+",\"expiredSourceAliases\":["+expiredJson+"]}");
    }
}
