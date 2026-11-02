package org.ps4java.auth;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Objects;

/** Streaming exact-token redaction, including tokens split over writes/flushes. */
final class AuthLogGuard extends OutputStream {
    final OutputStream output;final byte[]secret,pending;
    // Only bytes already proven safe enter this buffer. A possible token prefix
    // stays in pending across writes and flushes, exactly as in the old guard.
    final byte[]safe=new byte[8192];int safeCount;
    static final byte[]REDACTED="<redacted-account-token>".getBytes(StandardCharsets.UTF_8);
    static final byte[]PREFIX="<redacted-account-token-prefix>".getBytes(StandardCharsets.UTF_8);
    int count;boolean closed;
    AuthLogGuard(OutputStream output,char[]token){
        this.output=output;this.secret=new String(token).getBytes(StandardCharsets.UTF_8);pending=new byte[Math.max(1,secret.length)];
    }
    boolean prefix(){for(int i=0;i<count;i++)if(pending[i]!=secret[i])return false;return true;}
    void ensureOpen()throws IOException{if(closed)throw new IOException("Account log filter closed");}
    void drain()throws IOException{if(safeCount!=0){output.write(safe,0,safeCount);Arrays.fill(safe,0,safeCount,(byte)0);safeCount=0;}}
    void emit(int b)throws IOException{if(safeCount==safe.length)drain();safe[safeCount++]=(byte)b;}
    void accept(int value)throws IOException{
        if(closed)throw new IOException("Account log filter closed");
        if(secret.length==0){emit(value);return;}
        pending[count++]=(byte)value;
        while(count>0&&!prefix()){emit(pending[0]);System.arraycopy(pending,1,pending,0,--count);}
        if(count==secret.length){for(byte b:REDACTED)emit(b);Arrays.fill(pending,(byte)0);count=0;}
    }
    @Override public synchronized void write(int value)throws IOException{ensureOpen();accept(value);}
    @Override public synchronized void write(byte[]b,int off,int len)throws IOException{
        ensureOpen();Objects.checkFromIndexSize(off,len,b.length);
        if(secret.length==0){drain();output.write(b,off,len);return;}
        for(int i=off;i<off+len;i++)accept(b[i]);drain();
    }
    @Override public synchronized void flush()throws IOException{ensureOpen();drain();output.flush();} // Never flush a partial token prefix.
    @Override public synchronized void close()throws IOException{
        if(closed)return;
        try{if(count>0)for(byte b:PREFIX)emit(b);drain();output.flush();}finally{Arrays.fill(secret,(byte)0);Arrays.fill(pending,(byte)0);Arrays.fill(safe,(byte)0);count=0;safeCount=0;closed=true;}
        // Underlying run/instance streams remain owned by RealMinecraftStart.
    }
}
