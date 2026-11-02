package org.ps4java.auth;
import java.util.*;
import java.io.*;
public final class PlatformSessionReference {
 public static void main(String[]args)throws Exception {
  String id="12345678-1234-1234-1234-123456789abc";char[]token="FIXTURE_REFRESH_TOKEN".toCharArray();
  byte[]value=PlatformSession.encode(id,token);
  if(!Arrays.equals(token,PlatformSession.decode(id,value)))throw new AssertionError("Save round trip");
  try{PlatformSession.decode("12345678-1234-1234-1234-123456789abd",value);throw new AssertionError("Registration mismatch");}catch(IOException expected){}
  if(PlatformSession.decode(id,null)!=null)throw new AssertionError("Missing account");
  try{PlatformSession.decode(id,new byte[65537]);throw new AssertionError("Bounds");}catch(IOException expected){}
  Arrays.fill(value,(byte)0);Arrays.fill(token,'\0');
  System.out.println("PLATFORM_SESSION_CODEC_PASS nativeSaveData=false coldStartRefresh=false physicalPS4=false");
 }
}
