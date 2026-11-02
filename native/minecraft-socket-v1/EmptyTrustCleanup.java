import java.io.*;
import java.net.*;
import java.lang.reflect.*;
import java.security.*;
import javax.net.ssl.*;

/** Reproduce the exact empty-trust precursor seen before Net.available failed. */
public class EmptyTrustCleanup {
    public static void main(String[] args)throws Exception {
        SecureRandom random=SecureRandom.getInstance("DRBG","SUN");
        Method method=SocketStreamProbe.class.getDeclaredMethod("context",boolean.class,boolean.class,boolean.class,SecureRandom.class);method.setAccessible(true);
        SSLContext server=(SSLContext)method.invoke(null,true,false,false,random);
        KeyStore empty=KeyStore.getInstance("JKS","SUN");empty.load(null,null);
        TrustManagerFactory tm=TrustManagerFactory.getInstance("PKIX","SunJSSE");tm.init(empty);
        SSLContext client=SSLContext.getInstance("TLSv1.3","SunJSSE");client.init(null,tm.getTrustManagers(),random);
        InetAddress loop=InetAddress.getByAddress(new byte[]{127,0,0,1});Throwable[] peerFailure=new Throwable[1];
        try(SSLServerSocket listener=(SSLServerSocket)server.getServerSocketFactory().createServerSocket(0,1,loop)){
            listener.setSoTimeout(5000);
            Thread peer=new Thread(()->{try(SSLSocket s=(SSLSocket)listener.accept()){s.setSoTimeout(5000);s.startHandshake();}catch(Throwable t){peerFailure[0]=t;}});peer.setDaemon(true);peer.start();
            Throwable failure=null;Socket raw=new Socket();raw.connect(new InetSocketAddress(loop,listener.getLocalPort()),3000);
            try(SSLSocket s=(SSLSocket)client.getSocketFactory().createSocket(raw,"ps4java-tls.test",listener.getLocalPort(),true)){
                s.setSoTimeout(5000);SSLParameters p=s.getSSLParameters();p.setEndpointIdentificationAlgorithm("HTTPS");s.setSSLParameters(p);
                try{s.startHandshake();}catch(Throwable t){failure=t;}
            }finally{raw.close();}
            peer.join(10000);if(peer.isAlive()||!(failure instanceof SSLException)||!(peerFailure[0] instanceof IOException))throw new AssertionError("Empty trust cleanup wrong outcome "+failure);
            boolean precursor=false;for(Throwable p=failure;p!=null;p=p.getCause())if(p instanceof java.security.InvalidAlgorithmParameterException&&p.getMessage().contains("trustAnchors"))precursor=true;
            if(!precursor)throw new AssertionError("Different failure");
            System.out.println("EMPTY_TRUST_REJECTED_WITH_SSL_EXCEPTION_AND_PEER_CLOSED "+failure.getClass().getName());
        }
    }
}
