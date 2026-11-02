package org.ps4java.services;

import java.io.*;
import java.nio.file.*;
import java.security.*;
import javax.net.ssl.*;

/** Uses the packaged, inventoried public JDK CA bundle. Never an accept-all manager. */
public final class TrustedHttps {
    private static boolean configured;
    public static synchronized void configure()throws Exception {
        if(configured)return;
        Path store=Path.of(System.getProperty("ps4java.trustStore","/app0/runtime/lib/security/cacerts"));
        if(Files.isSymbolicLink(store)||!Files.isRegularFile(store)||Files.size(store)<10000||Files.size(store)>1024*1024)throw new GeneralSecurityException("Packaged certificate trust store missing or invalid");
        KeyStore keys=KeyStore.getInstance("JKS");try(InputStream input=Files.newInputStream(store)){keys.load(input,"changeit".toCharArray());}
        if(keys.size()<20)throw new GeneralSecurityException("Packaged certificate trust store has too few anchors");
        TrustManagerFactory trust=TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());trust.init(keys);
        SSLContext tls=SSLContext.getInstance("TLS");tls.init(null,trust.getTrustManagers(),null);
        // Certificate-chain validation is explicit. HttpsURLConnection retains its default hostname verifier.
        SSLContext.setDefault(tls);HttpsURLConnection.setDefaultSSLSocketFactory(tls.getSocketFactory());
        System.setProperty("javax.net.ssl.trustStore",store.toString());System.setProperty("javax.net.ssl.trustStoreType","JKS");
        configured=true;
    }
    public static String reason(Throwable problem){
        for(Throwable p=problem;p!=null;p=p.getCause()){
            if(p instanceof java.net.UnknownHostException)return "dns_resolution";
            if(p instanceof java.net.SocketTimeoutException)return "connection_timeout";
            if(p instanceof java.net.ConnectException)return "connection_refused_or_route";
            if(p instanceof java.security.cert.CertificateException||p instanceof java.security.cert.CertPathValidatorException)return "certificate_validation";
            if(p instanceof GeneralSecurityException)return "trust_store_or_crypto";
            if(p instanceof SSLException)return "tls_handshake";
        }
        return "transport_or_response";
    }
}
