package org.ps4java.launch;
import io.netty.bootstrap.*;
import io.netty.channel.*;
import io.netty.channel.local.*;
import java.net.*;
import java.util.*;
import java.util.concurrent.*;
/** Uses Minecraft's unchanged Netty libraries and real in-process channels. */
public final class NettyWorldProbe {
 public static int run() throws Exception {
  String enumeration="native_query_not_attempted";int interfaces=0,addresses=0;
  try {Enumeration<NetworkInterface> values=NetworkInterface.getNetworkInterfaces();
   while(values!=null&&values.hasMoreElements()) {NetworkInterface n=values.nextElement();interfaces++;n.isUp();n.isLoopback();n.supportsMulticast();n.isPointToPoint();n.getHardwareAddress();
    Enumeration<InetAddress> a=n.getInetAddresses();while(a.hasMoreElements()){InetAddress ip=a.nextElement();addresses++;NetworkInterface.getByInetAddress(ip);}NetworkInterface.getByName(n.getName());NetworkInterface.getByIndex(n.getIndex());}
   enumeration="native_enumeration_returned";
  }catch(SocketException unavailable){enumeration="SocketException_native_enumeration_unavailable";}
  // Netty's own fallback policy handles unavailable enumeration. No fabricated
  // address, MAC, network identity or successful enumeration is supplied here.
  EventLoopGroup group=new DefaultEventLoopGroup(1);Channel server=null,client=null;
  CompletableFuture<String> received=new CompletableFuture<>();
  try {
   LocalAddress address=new LocalAddress("ps4java-world-preflight");
   server=new ServerBootstrap().group(group).channel(LocalServerChannel.class)
    .childHandler(new ChannelInitializer<LocalChannel>(){protected void initChannel(LocalChannel c){c.pipeline().addLast(new ChannelInboundHandlerAdapter(){public void channelRead(ChannelHandlerContext x,Object value){x.writeAndFlush("ack:"+value);}});}})
    .bind(address).sync().channel();
   client=new Bootstrap().group(group).channel(LocalChannel.class)
    .handler(new ChannelInitializer<LocalChannel>(){protected void initChannel(LocalChannel c){c.pipeline().addLast(new ChannelInboundHandlerAdapter(){public void channelRead(ChannelHandlerContext x,Object value){received.complete(String.valueOf(value));}public void exceptionCaught(ChannelHandlerContext x,Throwable t){received.completeExceptionally(t);}});}})
    .connect(address).sync().channel();
   client.writeAndFlush("Minecraft1.20.1").sync();
   if(!received.get(10,TimeUnit.SECONDS).equals("ack:Minecraft1.20.1"))throw new AssertionError("Local Netty roundtrip");
   if(server.id().asLongText().isEmpty()||client.id().asLongText().isEmpty()||server.id().equals(client.id()))throw new AssertionError("Netty channel IDs");
   System.out.println("REAL_MINECRAFT_NETTY {\"roundtrip\":true,\"distinctChannelIds\":true,\"enumeration\":\""+enumeration+"\",\"interfaces\":"+interfaces+",\"addresses\":"+addresses+",\"syntheticInterfaces\":false}");return 1;
  }finally{if(client!=null)client.close().syncUninterruptibly();if(server!=null)server.close().syncUninterruptibly();group.shutdownGracefully(0,2,TimeUnit.SECONDS).syncUninterruptibly();}
 }
 public static void main(String[] args)throws Exception{if(run()!=1)throw new AssertionError();}
}
