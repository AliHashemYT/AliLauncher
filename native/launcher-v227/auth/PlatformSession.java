package org.ps4java.auth;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.ps4java.services.Json;
/** OS SaveData encryption at rest, scoped to this app and PS4 user; not a jailbreak-proof keystore. */
final class PlatformSession {
 static native int probe();
 static native byte[] read()throws IOException;
 static native void write(byte[] value)throws IOException;
 static native void forget()throws IOException;
 static native boolean enabled();
 static char[] decode(String client,byte[] bytes)throws IOException {
  if(bytes==null)return null;if(bytes.length>65536)throw new IOException("Account save bounds");
  Map<String,Object> m=Json.object(Json.parse(new String(bytes,StandardCharsets.UTF_8)));
  if(Json.number(m,"schema",0)!=1||!client.equals(Json.text(m,"client","")))throw new IOException("Account save registration mismatch; sign in again");
  String token=Json.text(m,"refresh","");if(token.isEmpty()||token.length()>32768)throw new IOException("Account save bounds");return token.toCharArray();
 }
 static byte[] encode(String client,char[] token)throws IOException {
  if(!client.matches("[0-9a-fA-F-]{36}")||token.length<1||token.length>32768)throw new IOException("Account save bounds");
  return Json.encode(Map.of("schema",1,"client",client,"refresh",new String(token))).getBytes(StandardCharsets.UTF_8);
 }
 static void save(String client,char[]token)throws IOException {byte[]bytes=encode(client,token);try{write(bytes);}finally{Arrays.fill(bytes,(byte)0);}}
 static char[] restore(String client)throws IOException {byte[]bytes=read();try{return decode(client,bytes);}finally{if(bytes!=null)Arrays.fill(bytes,(byte)0);}}
}
