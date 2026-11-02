package org.ps4java.launch;

/** Bound speculative spare capacity, not the game, heap or amount of live geometry. */
public final class MeshGrowth {
 public static final long SPARE_BUDGET=32L*1024*1024;
 public static int quantum(int capacity,int increment){
  if(capacity<0||increment<0)throw new IllegalArgumentException("Invalid original arena geometry");
  int a=capacity,b=increment;while(b!=0){int r=a%b;a=b;b=r;}return Math.max(1,a);
 }
 public static int minimum(int capacity,int used,int incoming,int increment){
  return minimum(capacity,used,incoming,increment,quantum(capacity,increment));
 }
 public static int minimum(int capacity,int used,int incoming,int increment,int quantum){
  if(capacity<0||used<0||used>capacity||incoming<0||increment<0)throw new IllegalArgumentException("Invalid mesh growth inputs");
  if(quantum<=0||capacity%quantum!=0)throw new IllegalArgumentException("Unaligned mesh capacity");
  int required=Math.addExact(used,incoming);
  // An upload may fail because free segments are scattered. Compact them at
  // the existing capacity rather than growing an arena which is already big enough.
  if(required<=capacity)return capacity;
  return Math.toIntExact(alignUp(Math.max((long)required,(long)capacity+increment),quantum));
 }
 private static long alignUp(long value,int quantum){return Math.multiplyExact(Math.floorDiv(Math.addExact(value,quantum-1L),quantum),(long)quantum);}
 public static int preferred(int capacity,int minimum,long liveSpare,int quantum){
  if(quantum<=0||capacity%quantum!=0||minimum%quantum!=0)throw new IllegalArgumentException("Unaligned mesh growth");
  if(minimum<=capacity)return minimum;
  long step=Math.min(4L*1024*1024,Math.max(64L*1024,capacity/4L));
  long goal=Math.max((long)minimum,capacity+step);
  long allowance=Math.max(0,SPARE_BUDGET-Math.max(0,liveSpare));
  // Byte-perfect copies are insufficient: Sodium divides vertex offsets by
  // their stride. Preserve the original arena's allocation quantum at EVERY
  // growth/compaction, including rounding and memory-pressure fallback.
  long maxAligned=(Math.min(Integer.MAX_VALUE,(long)minimum+allowance)/quantum)*quantum;
  return Math.toIntExact(Math.max(minimum,Math.min(alignUp(goal,quantum),maxAligned)));
 }
 private MeshGrowth(){}
}
