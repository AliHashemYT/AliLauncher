import java.net.*;
public final class InetAddressReference {
 static native void install(Class<?>[] classes,boolean missing);
 static native String exercise(int mode) throws UnknownHostException;
 static native int cleanupState();
 static int checks;
 static void require(boolean ok) {++checks;if(!ok)throw new AssertionError("Address reference "+checks);}
 public static void main(String[] args)throws Exception {
  System.load(args[0]);int mode=Integer.parseInt(args[1]);
  String[] names={"java.net.InetAddress","java.net.Inet4Address","java.net.Inet6Address","java.net.InetAddressImplFactory","java.net.Inet4AddressImpl"};
  Class<?>[] classes=new Class<?>[5];for(int i=0;i<5;++i)classes[i]=Class.forName(names[i],false,null);
  install(classes,mode==9);
  if(mode==9){
   try{Class.forName(names[0],true,null);throw new AssertionError("Missing native accepted");}catch(UnsatisfiedLinkError expected){require(expected.getMessage().contains("InetAddress.init"));}
   // Class initialization is permanently failed in this VM, matching the
   // console's later XML/Log4j failure rather than merely class absence.
   try{XmlRuntimeProbe.run();throw new AssertionError("Poisoned class accepted");}catch(NoClassDefFoundError expected){require(expected.getMessage().contains("InetAddress"));}
  }else{
   require(InetAddress.getByAddress(new byte[]{127,0,0,1}).isLoopbackAddress());
   require(InetAddress.getByName("192.0.2.7").getHostAddress().equals("192.0.2.7"));
   require(InetAddress.getByAddress(new byte[16]) instanceof Inet6Address);
   require(InetAddress.getLoopbackAddress() instanceof Inet4Address);
   if(mode<=1){
    require(exercise(mode).equals((mode==0?"ps4java.test":"localhost")+"|192.0.2.7|2|1|1|1|1|0"));
   }else{
    try{exercise(mode);throw new AssertionError("Injected failure accepted");}
    catch(UnknownHostException e){require(mode==2||mode==3);}
    catch(OutOfMemoryError e){require(mode==4);}
    catch(NullPointerException e){require(mode==5);}
    require(cleanupState()==(mode==2?100:mode==5?0:110));
   }
   if(mode==0){
    require(MinecraftLibrariesProbe.run()==255);require(MinecraftLibrariesProbe.checks==41);
    require(MinecraftSupportProbe.run()==63);require(MinecraftSupportProbe.checks==35);
    require(XmlRuntimeProbe.run()==16);
   }
  }
  System.out.println("INET_REFERENCE "+mode+" "+checks);
 }
}
