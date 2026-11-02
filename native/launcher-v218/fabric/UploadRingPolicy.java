package org.ps4java.launch;

/** Limit only ImmediatelyFast's temporary persistent upload ring, not live meshes,
 * textures, the GPU arena or Java heap. Its original oversized-upload path remains. */
public final class UploadRingPolicy {
 public static final long MAX_MIB=64;
 public static long mebibytes(long requested){
  if(requested<=0)throw new IllegalArgumentException("ImmediatelyFast upload ring must be positive");
  long actual=Math.min(requested,MAX_MIB);
  System.out.println("ORBIS_UPLOAD_RING requestedMiB="+requested+" actualMiB="+actual+" persistentFastUploadRetained=true upstreamFencesRetained=true configFileUnchanged=true");
  return actual;
 }
}
