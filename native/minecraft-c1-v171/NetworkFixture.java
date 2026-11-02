package org.ps4java.launch;
import java.net.*;
import java.util.*;
/** Host-only synthetic BSD ABI fixtures; never included as native PS4 data. */
public final class NetworkFixture {
 private static native void mode(int value);
 private static native boolean bound(InetAddress value);
 private static int checks;
 private static void check(boolean value){if(!value)throw new AssertionError("network fixture check "+checks);checks++;}
 private static void unavailable(int value)throws Exception{mode(value);try{NetworkInterface.getNetworkInterfaces();throw new AssertionError("accepted malformed/unavailable fixture "+value);}catch(SocketException expected){checks++;}}
 public static void main(String[] args)throws Exception{
  System.load(args[0]);
  if(args.length>1){mode(Integer.parseInt(args[1]));NettyWorldProbe.run();return;}
  mode(0);List<NetworkInterface> all=Collections.list(NetworkInterface.getNetworkInterfaces());check(all.size()==2);
  NetworkInterface lo=NetworkInterface.getByName("lo0"),en=NetworkInterface.getByName("fixture0");check(lo!=null&&en!=null);
  check(lo.isUp()&&lo.isLoopback()&&!lo.supportsMulticast());check(en.isUp()&&!en.isLoopback()&&!en.isPointToPoint()&&en.supportsMulticast());
  check(en.getIndex()==7&&NetworkInterface.getByIndex(7).getName().equals("fixture0"));
  InetAddress ip=InetAddress.getByAddress(new byte[]{(byte)192,0,2,5});check(NetworkInterface.getByInetAddress(ip).getName().equals("fixture0"));
  check(bound(ip)&&!bound(InetAddress.getByAddress(new byte[]{(byte)192,0,2,99})));
  check(Arrays.equals(en.getHardwareAddress(),new byte[]{2,3,4,5,6,7}));check(lo.getHardwareAddress()==null);
  InterfaceAddress binding=en.getInterfaceAddresses().get(0);check(binding.getNetworkPrefixLength()==24&&binding.getBroadcast().getHostAddress().equals("192.0.2.255"));
  check(NetworkInterface.getByName("absent")==null&&NetworkInterface.getByIndex(98)==null);
  try{en.getMTU();throw new AssertionError("fabricated MTU");}catch(SocketException expected){checks++;}
  for(int i=1;i<=6;i++)unavailable(i);
  mode(0);check(NetworkInterface.getByName("fixture0").isUp());
  System.out.println("NETWORK_FIXTURE_PASS checks="+checks+" syntheticHostOnly=true targetEnumerationVerified=false");
 }
}
