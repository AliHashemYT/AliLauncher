package org.ps4java.launch;

/** Bound speculative spare capacity, not the game, heap or amount of live geometry. */
public final class MeshGrowth {
 public static final long SPARE_BUDGET=32L*1024*1024;
 public static int minimum(int capacity,int used,int incoming,int increment){
  if(capacity<0||used<0||used>capacity||incoming<0||increment<0)throw new IllegalArgumentException("Invalid mesh growth inputs");
  int required=Math.addExact(used,incoming);
  // An upload may fail because free segments are scattered. Compact them at
  // the existing capacity rather than growing an arena which is already big enough.
  if(required<=capacity)return capacity;
  return Math.max(required,Math.addExact(capacity,increment));
 }
 public static int preferred(int capacity,int minimum,long liveSpare){
  if(minimum<=capacity)return minimum;
  long step=Math.min(4L*1024*1024,Math.max(64L*1024,capacity/4L));
  long goal=Math.max((long)minimum,capacity+step);
  long allowance=Math.max(0,SPARE_BUDGET-Math.max(0,liveSpare));
  return (int)Math.min(Integer.MAX_VALUE,Math.min(goal,(long)minimum+allowance));
 }
 private MeshGrowth(){}
}
