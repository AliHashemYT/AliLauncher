package org.ps4java.launch;
import java.util.concurrent.CompletableFuture;
public final class CoarseFixture {
 public int integer(int a,int b){return a*31+b;}
 public static long wide(long a,int b){return a*65537L+b;}
 public double floating(double v){return v*0.125;}
 public Object reference(Object v){return v;}
 public void failure(RuntimeException value){throw value;}
 public CompletableFuture<?> future(CompletableFuture<?> value){return value;}
 public synchronized boolean locked(){return Thread.holdsLock(this);}
}
