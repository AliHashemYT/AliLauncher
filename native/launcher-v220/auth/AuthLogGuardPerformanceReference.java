package org.ps4java.auth;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Synthetic tokens only. Check identical streaming redaction, not real account data. */
public final class AuthLogGuardPerformanceReference {
 static final class Sink extends ByteArrayOutputStream {
  int byteCalls,bulkCalls;boolean closed;
  @Override public synchronized void write(int b){byteCalls++;super.write(b);}
  @Override public synchronized void write(byte[] b,int o,int n){bulkCalls++;super.write(b,o,n);}
  @Override public void close(){closed=true;}
 }
 public static void main(String[] ignored)throws Exception {
  Random random=new Random(204);
  for(String secret:new String[]{"","a","abababa","synthetic.jwt.token.204","é测试204"})for(int sample=0;sample<150;sample++){
   Sink oldSink=new Sink(),newSink=new Sink();LegacyAuthLogGuard old=new LegacyAuthLogGuard(oldSink,secret.toCharArray());AuthLogGuard next=new AuthLogGuard(newSink,secret.toCharArray());
   StringBuilder text=new StringBuilder();for(int i=0;i<80;i++)text.append(random.nextInt(4)==0?secret:" safe text é "+random.nextInt(100));
   if(!secret.isEmpty())text.append(secret.substring(0,Math.max(1,secret.length()/2)));
   byte[] bytes=text.toString().getBytes(StandardCharsets.UTF_8);int at=0;
   while(at<bytes.length){int n=Math.min(bytes.length-at,1+random.nextInt(51));if(random.nextBoolean()){old.write(bytes,at,n);next.write(bytes,at,n);}else for(int j=0;j<n;j++){old.write(bytes[at+j]);next.write(bytes[at+j]);}at+=n;
    if(random.nextInt(3)==0){old.flush();next.flush();if(!Arrays.equals(oldSink.toByteArray(),newSink.toByteArray()))throw new AssertionError("Flush changed redaction");}
   }
   old.close();next.close();if(!Arrays.equals(oldSink.toByteArray(),newSink.toByteArray()))throw new AssertionError("Stream output changed");
   if(newSink.closed)throw new AssertionError("Run log ownership changed");for(byte b:next.secret)if(b!=0)throw new AssertionError("Secret not cleared");
  }
  byte[] line=("Chunk pipeline synthetic benchmark "+"x".repeat(990)+"\n").getBytes(StandardCharsets.UTF_8);
  Sink oldSink=new Sink(),newSink=new Sink();LegacyAuthLogGuard old=new LegacyAuthLogGuard(oldSink,"synthetic.jwt.token.204".toCharArray());AuthLogGuard next=new AuthLogGuard(newSink,"synthetic.jwt.token.204".toCharArray());
  for(int i=0;i<1000;i++){old.write(line);old.flush();next.write(line);next.flush();}old.close();next.close();
  if(!Arrays.equals(oldSink.toByteArray(),newSink.toByteArray())||newSink.byteCalls!=0||newSink.bulkCalls>1000)throw new AssertionError("Output not batched");
  System.out.println("AUTH_LOG_BATCH_REFERENCE_PASS splitAndFlushCases=750 legacyByteWrites="+oldSink.byteCalls+" newByteWrites="+newSink.byteCalls+" newBulkWrites="+newSink.bulkCalls+" identicalRedaction=true underlyingOwnershipPreserved=true physicalPs4=false");
 }
}
