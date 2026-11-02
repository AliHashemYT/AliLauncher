package org.ps4java.auth;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

/** Streaming exact-token redaction, including tokens split over writes/flushes. */
final class AuthLogGuard extends OutputStream {
    final OutputStream output;final byte[]secret,pending;
    int count;boolean closed;
    AuthLogGuard(OutputStream output,char[]token){
        this.output=output;this.secret=new String(token).getBytes(StandardCharsets.UTF_8);pending=new byte[Math.max(1,secret.length)];
    }
    boolean prefix(){for(int i=0;i<count;i++)if(pending[i]!=secret[i])return false;return true;}
    @Override public synchronized void write(int value)throws IOException{
        if(closed)throw new IOException("Account log filter closed");
        if(secret.length==0){output.write(value);return;}
        pending[count++]=(byte)value;
        while(count>0&&!prefix()){output.write(pending[0]);System.arraycopy(pending,1,pending,0,--count);}
        if(count==secret.length){output.write("<redacted-account-token>".getBytes(StandardCharsets.UTF_8));Arrays.fill(pending,(byte)0);count=0;}
    }
    @Override public synchronized void write(byte[]b,int off,int len)throws IOException{for(int i=0;i<len;i++)write(b[off+i]);}
    @Override public synchronized void flush()throws IOException{output.flush();} // Never flush a partial token prefix.
    @Override public synchronized void close()throws IOException{
        if(closed)return;if(count>0)output.write("<redacted-account-token-prefix>".getBytes(StandardCharsets.UTF_8));
        Arrays.fill(secret,(byte)0);Arrays.fill(pending,(byte)0);count=0;output.flush();closed=true;
        // Underlying run/instance streams remain owned by RealMinecraftStart.
    }
}
