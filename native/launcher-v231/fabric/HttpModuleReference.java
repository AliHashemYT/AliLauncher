package org.ps4java.fabric;
import java.io.*;
import java.net.*;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.*;
import java.time.Duration;
import java.util.concurrent.*;
import javax.net.ssl.*;

/** Real source-built HttpClient IO. Loopback fixtures only; never contacts Controlify. */
public final class HttpModuleReference {
 static void check(boolean value,String message){if(!value)throw new AssertionError(message);}
 static SSLContext context(Path file,boolean trust)throws Exception{
  KeyStore keys=KeyStore.getInstance("PKCS12");try(var in=Files.newInputStream(file)){keys.load(in,"fixture-only".toCharArray());}
  var km=KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());km.init(keys,"fixture-only".toCharArray());
  var tm=TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());tm.init(keys);
  SSLContext result=SSLContext.getInstance("TLS");result.init(trust?null:km.getKeyManagers(),tm.getTrustManagers(),new SecureRandom());return result;
 }
 static final class Server implements AutoCloseable{
  final ServerSocket server;final ExecutorService executor=Executors.newCachedThreadPool(r->{Thread t=new Thread(r,"HTTP fixture");t.setDaemon(true);return t;});
  volatile boolean closing;volatile int posts;volatile Throwable unexpected;
  Server(SSLContext ssl)throws Exception{
   server=ssl==null?new ServerSocket():ssl.getServerSocketFactory().createServerSocket();
   server.bind(new InetSocketAddress("127.0.0.1",0));
   executor.submit(()->{while(!closing)try{Socket socket=server.accept();executor.submit(()->handle(socket));}catch(IOException e){if(!closing)unexpected=e;}});
  }
  URI uri(String path){return URI.create((server instanceof SSLServerSocket?"https":"http")+"://127.0.0.1:"+server.getLocalPort()+path);}
  void handle(Socket socket){try(socket){
   socket.setSoTimeout(3000);if(socket instanceof SSLSocket)((SSLSocket)socket).startHandshake();
   BufferedReader in=new BufferedReader(new InputStreamReader(socket.getInputStream(),StandardCharsets.US_ASCII));
   String first=in.readLine();if(first==null)return;int length=0;
   for(String h;(h=in.readLine())!=null&&!h.isEmpty();)if(h.toLowerCase(java.util.Locale.ROOT).startsWith("content-length:"))length=Integer.parseInt(h.substring(15).trim());
   if(length>8192)throw new IOException("Fixture body too large");
   char[] data=new char[length];for(int offset=0;offset<length;){int n=in.read(data,offset,length-offset);if(n<0)throw new EOFException();offset+=n;}
   if(first.contains(" /slow ")){Thread.sleep(1800);return;}
   if(first.contains(" /redirect ")){socket.getOutputStream().write("HTTP/1.1 302 Found\r\nLocation: /ok\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".getBytes(StandardCharsets.US_ASCII));return;}
   if(first.startsWith("POST ")){check(new String(data).equals("{\"controller\":\"fixture\"}"),"POST body preserved");posts++;}
   byte[] response="{\"ok\":true}".getBytes(StandardCharsets.UTF_8);
   socket.getOutputStream().write(("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "+response.length+"\r\nConnection: close\r\n\r\n").getBytes(StandardCharsets.US_ASCII));socket.getOutputStream().write(response);
  }catch(SSLException expected){/* Strict trust/hostname rejection tests. */}catch(Throwable e){if(!closing)unexpected=e;}}
  public void close()throws IOException{closing=true;server.close();executor.shutdownNow();}
 }
 static HttpRequest request(URI uri){return HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(10)).build();}
 static void rejected(HttpClient client,URI uri,Class<?> kind)throws Exception{
  try{client.send(request(uri),HttpResponse.BodyHandlers.ofString());throw new AssertionError("Expected "+kind.getSimpleName());}
  catch(IOException e){boolean found=false;for(Throwable t=e;t!=null;t=t.getCause())if(kind.isInstance(t))found=true;check(found,"Wrong failure type: "+e.getClass());}
 }
 public static void main(String[] args)throws Exception{
  var reference=ModuleLayer.boot().configuration().findModule("java.net.http").orElseThrow().reference();
  check(reference.location().orElseThrow().getScheme().equals("file"),"Desktop HTTP module substituted");
  check(HttpClient.class.getClassLoader()==ClassLoader.getPlatformClassLoader(),"Wrong HTTP module loader");
  for(String name:new String[]{"java.net.http.HttpClient","java.net.http.HttpRequest","java.net.http.HttpRequest$BodyPublishers","java.net.http.HttpResponse$BodyHandlers","java.net.http.WebSocket"})Class.forName(name);
  HttpClient client=HttpClient.newHttpClient();
  try(Server plain=new Server(null)){
   // Same synchronous API sequence used by upstream SubmitUnknownControllerScreen.submit.
   var post=HttpRequest.newBuilder(plain.uri("/report")).timeout(Duration.ofSeconds(10)).header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString("{\"controller\":\"fixture\"}")).build();
   var response=client.send(post,HttpResponse.BodyHandlers.ofString());
   check(response.statusCode()==200&&response.body().equals("{\"ok\":true}")&&plain.posts==1,"Controlify-style synchronous POST failed");
   response=client.sendAsync(post,HttpResponse.BodyHandlers.ofString()).get(5,TimeUnit.SECONDS);
   check(response.statusCode()==200&&plain.posts==2,"Async POST failed");
   var redirects=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).followRedirects(HttpClient.Redirect.NORMAL).build();
   check(redirects.send(request(plain.uri("/redirect")),HttpResponse.BodyHandlers.ofString()).statusCode()==200,"Redirect failed");
   long start=System.nanoTime();
   try{client.send(HttpRequest.newBuilder(plain.uri("/slow")).timeout(Duration.ofMillis(200)).build(),HttpResponse.BodyHandlers.ofString());throw new AssertionError("Timeout missing");}catch(HttpTimeoutException expected){}
   check(System.nanoTime()-start<3_000_000_000L,"Request deadline unbounded");
   check(plain.unexpected==null,"Fixture failed: "+plain.unexpected);
  }
  int refused;try(ServerSocket temp=new ServerSocket(0,1,InetAddress.getByName("127.0.0.1"))){refused=temp.getLocalPort();}
  rejected(client,URI.create("http://127.0.0.1:"+refused+"/"),ConnectException.class);
  Path key=Path.of(args[0]);SSLContext trust=context(key,true);
  try(Server secure=new Server(context(key,false))){
   var trusted=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).sslContext(trust).build();
   check(trusted.send(request(secure.uri("/ok")),HttpResponse.BodyHandlers.ofString()).statusCode()==200,"Trusted HTTPS failed");
   rejected(client,secure.uri("/ok"),SSLHandshakeException.class);
   URI mismatch=URI.create(secure.uri("/ok").toString().replace("127.0.0.1","localhost"));
   rejected(trusted,mismatch,SSLHandshakeException.class);
  }
  System.out.println("SOURCE_HTTP_PASS syncPost=true asyncPost=true redirect=true timeout=true refusal=true trustedTls=true untrustedTlsRejected=true hostnameMismatchRejected=true upstreamContacted=false physicalPS4=false");
 }
}
