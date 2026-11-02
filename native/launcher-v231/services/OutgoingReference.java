package org.ps4java.services;
import java.net.*;
import java.io.*;
import java.util.concurrent.*;
import javax.naming.directory.*;
import java.util.*;
import io.netty.bootstrap.Bootstrap;
import io.netty.buffer.*;
import io.netty.channel.*;
import io.netty.channel.nio.NioEventLoopGroup;
import io.netty.channel.socket.nio.NioSocketChannel;
/** Real Netty outbound TCP/read/selector/refusal and JNDI entry, host fixtures only. */
public final class OutgoingReference {
 public static void main(String[]args)throws Exception {
  Class.forName("java.sql.Time");Class.forName("javax.naming.directory.DirContext");
  Class.forName("com.sun.jndi.dns.DnsContextFactory");
  System.setProperty("ps4java.dns.server","127.0.0.1");
  Hashtable<String,String> generic=new Hashtable<>();generic.put("java.naming.factory.initial","com.sun.jndi.dns.DnsContextFactory");generic.put("java.naming.provider.url","dns:");
  DirContext genericContext=new InitialDirContext(generic);
  try{if(!"dns://127.0.0.1/".equals(genericContext.getEnvironment().get("java.naming.provider.url")))throw new AssertionError("Minecraft's generic dns: did not select application resolver");}finally{genericContext.close();}
  // This is the actual vanilla resolver class whose <clinit> failed before TCP on PS4.
  Class.forName("fgc",true,OutgoingReference.class.getClassLoader());
  EventLoopGroup group=new NioEventLoopGroup(1);
  CompletableFuture<Integer>result=new CompletableFuture<>();
  try(ServerSocket server=new ServerSocket(0,1,InetAddress.getLoopbackAddress())) {
   Thread peer=new Thread(()->{try(Socket c=server.accept()){c.setSoTimeout(3000);int value=c.getInputStream().read();c.getOutputStream().write(value+1);}catch(Exception e){result.completeExceptionally(e);}});peer.start();
   Bootstrap client=new Bootstrap().group(group).channel(NioSocketChannel.class).option(ChannelOption.CONNECT_TIMEOUT_MILLIS,2000).handler(new SimpleChannelInboundHandler<ByteBuf>(){
    public void channelActive(ChannelHandlerContext c){c.writeAndFlush(Unpooled.wrappedBuffer(new byte[]{41}));}
    protected void channelRead0(ChannelHandlerContext c,ByteBuf b){result.complete((int)b.readUnsignedByte());c.close();}
    public void exceptionCaught(ChannelHandlerContext c,Throwable e){result.completeExceptionally(e);c.close();}
   });
   Channel channel=client.connect(InetAddress.getLoopbackAddress(),server.getLocalPort()).sync().channel();
   if(result.get(5,TimeUnit.SECONDS)!=42)throw new AssertionError("TCP read mismatch");channel.close().sync();peer.join(3000);if(peer.isAlive())throw new AssertionError("Peer did not finish");
   int closedPort;try(ServerSocket temp=new ServerSocket(0)){closedPort=temp.getLocalPort();}
   ChannelFuture refused=client.connect(InetAddress.getLoopbackAddress(),closedPort);if(!refused.await(4000)||refused.isSuccess())throw new AssertionError("Connect refusal did not complete");
  }finally{group.shutdownGracefully(0,2,TimeUnit.SECONDS).sync();}
  // Explicit test-local DNS means no system resolver/native ResolverConfiguration dependency.
  Hashtable<String,String>env=new Hashtable<>();env.put("java.naming.factory.initial","com.sun.jndi.dns.DnsContextFactory");env.put("java.naming.provider.url","dns://127.0.0.1:9/");env.put("com.sun.jndi.dns.timeout.initial","100");env.put("com.sun.jndi.dns.timeout.retries","1");
  long begin=System.nanoTime();DirContext context=new InitialDirContext(env);try{try{context.getAttributes("_minecraft._tcp.example.invalid",new String[]{"SRV"});throw new AssertionError("Unavailable DNS succeeded");}catch(javax.naming.NamingException expected){}}finally{context.close();}
  if(System.nanoTime()-begin>TimeUnit.SECONDS.toNanos(4))throw new AssertionError("DNS timeout unbounded");
  System.out.println("OUTGOING_REFERENCE_PASS actualMinecraftResolverClinit=true genericDnsUsesAppRouter=true realNettyTcp=true selectorRead=true connectRefusal=true boundedDnsFailure=true nativePS4=false");
 }
}
