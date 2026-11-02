import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.security.cert.*;
import java.security.spec.PKCS8EncodedKeySpec;
import java.util.Arrays;
import javax.net.ssl.*;

/** Loopback-only public test identity. No production trust manager is replaced. */
public final class SocketStreamProbe {
    private static int checks, mask;
    private static final String HOST="ps4java-tls.test";
    private static void check(boolean value) { if(!value)throw new IllegalStateException("Socket stream assertion "+checks);++checks; }
    public static int checks(){return checks;}
    public static int mask(){return mask;}
    public static int run()throws Exception{return exercise(SecureRandom.getInstance("NativePRNGNonBlocking","SUN"));}
    public static int hostReference()throws Exception{return exercise(SecureRandom.getInstance("DRBG","SUN"));}
    private static byte[] resource(String name)throws Exception {
        try(InputStream in=SocketStreamProbe.class.getResourceAsStream("/tls-test/"+name)){
            if(in==null)throw new FileNotFoundException("Public TLS test fixture");
            byte[] data=in.readNBytes(8193);if(data.length==0||data.length>8192||in.read()!=-1)throw new IOException("Fixture bound");return data;
        }
    }
    private static SSLContext context(boolean server,boolean wrongRoot,boolean expired,SecureRandom random)throws Exception {
        CertificateFactory cf=CertificateFactory.getInstance("X.509");
        X509Certificate root=(X509Certificate)cf.generateCertificate(new ByteArrayInputStream(resource(wrongRoot?"unrelated-test-root.der":"test-root.der")));
        KeyStore trust=KeyStore.getInstance("JKS","SUN");trust.load(null,null);trust.setCertificateEntry("public-test-only",root);
        TrustManagerFactory tm=TrustManagerFactory.getInstance("PKIX","SunJSSE");tm.init(trust);KeyManager[] keys=null;
        if(server){
            X509Certificate leaf=(X509Certificate)cf.generateCertificate(new ByteArrayInputStream(resource(expired?"expired-test-server.der":"test-server.der")));
            byte[] encoded=resource("PUBLIC-TEST-SERVER-KEY.pk8");PrivateKey key;
            try{key=KeyFactory.getInstance("EC","SunEC").generatePrivate(new PKCS8EncodedKeySpec(encoded));}finally{Arrays.fill(encoded,(byte)0);}
            X509Certificate[] chain={leaf,root};
            keys=new KeyManager[]{new X509ExtendedKeyManager(){
                private String alias(String type){return "EC".equals(type)?"public-test-server":null;}
                public String[] getClientAliases(String t,java.security.Principal[] i){return null;}
                public String chooseClientAlias(String[] t,java.security.Principal[] i,Socket s){return null;}
                public String[] getServerAliases(String t,java.security.Principal[] i){return alias(t)==null?null:new String[]{alias(t)};}
                public String chooseServerAlias(String t,java.security.Principal[] i,Socket s){return alias(t);}
                public X509Certificate[] getCertificateChain(String a){return "public-test-server".equals(a)?chain.clone():null;}
                public PrivateKey getPrivateKey(String a){return "public-test-server".equals(a)?key:null;}
            }};
        }
        SSLContext c=SSLContext.getInstance("TLSv1.3","SunJSSE");c.init(keys,tm.getTrustManagers(),random);return c;
    }
    private static int exercise(SecureRandom random)throws Exception {
        checks=mask=0;InetAddress loop=InetAddress.getByAddress(new byte[]{127,0,0,1});
        try(ServerSocket listener=new ServerSocket(0,1,loop);Socket client=new Socket()){
            client.connect(new InetSocketAddress(loop,listener.getLocalPort()),3000);client.setSoTimeout(3000);
            try(Socket server=listener.accept()){
                InputStream in=client.getInputStream();check(client.isConnected());check(in.available()==0);
                server.getOutputStream().write(new byte[]{17,31,47});server.getOutputStream().flush();
                long deadline=System.nanoTime()+3000000000L;int count;
                while((count=in.available())!=3&&System.nanoTime()<deadline)Thread.sleep(1);
                check(count==3);check(in.read()==17);check(in.available()==2);check(Arrays.equals(in.readNBytes(2),new byte[]{31,47}));check(in.available()==0);
                server.shutdownOutput();check(in.read()==-1);check(in.available()==0);client.close();
                boolean rejected=false;try{in.available();}catch(IOException expected){rejected=true;}check(rejected);
            }
        }
        mask|=1;
        for(int mode=0;mode<4;++mode){
            final int scenario=mode;SSLContext sc=context(true,false,mode==3,random),cc=context(false,mode==2,false,random);
            try(SSLServerSocket listener=(SSLServerSocket)sc.getServerSocketFactory().createServerSocket(0,1,loop)){
                listener.setSoTimeout(10000);listener.setEnabledProtocols(new String[]{"TLSv1.3"});
                Throwable[] failure=new Throwable[1];boolean[] exchanged=new boolean[1];
                Thread peer=new Thread(()->{try(SSLSocket socket=(SSLSocket)listener.accept()){
                    socket.setSoTimeout(5000);socket.startHandshake();int request=socket.getInputStream().read();
                    if(request!=23)throw new IOException("Request mismatch");socket.getOutputStream().write(71);socket.getOutputStream().flush();exchanged[0]=true;
                }catch(Throwable t){failure[0]=t;}},"SSLSocket-loopback-peer");peer.setDaemon(true);peer.start();
                boolean rejected=false,closeOk=false;
                Socket raw=new Socket();raw.connect(new InetSocketAddress(loop,listener.getLocalPort()),3000);raw.setSoTimeout(5000);
                try(SSLSocket socket=(SSLSocket)cc.getSocketFactory().createSocket(raw,mode==1?"wrong.ps4java-tls.test":HOST,listener.getLocalPort(),true)){
                    socket.setSoTimeout(5000);socket.setEnabledProtocols(new String[]{"TLSv1.3"});SSLParameters p=socket.getSSLParameters();p.setEndpointIdentificationAlgorithm("HTTPS");socket.setSSLParameters(p);
                    try{
                        socket.startHandshake();check(mode==0);check("TLSv1.3".equals(socket.getSession().getProtocol()));
                        socket.getOutputStream().write(23);socket.getOutputStream().flush();check(socket.getInputStream().read()==71);check(socket.getInputStream().read()==-1);
                    }catch(SSLHandshakeException expected){rejected=true;}
                }finally{raw.close();closeOk=true;}
                peer.join(15000);check(!peer.isAlive());check(closeOk);
                if(mode==0){check(!rejected);check(failure[0]==null);check(exchanged[0]);}
                else{check(rejected);check(!exchanged[0]);// TLS1.3 alert cleanup may end in a TCP reset at the server.
                    check(failure[0] instanceof IOException);}
            }
            mask|=2<<scenario;
        }
        check(mask==31);return mask;
    }
}
