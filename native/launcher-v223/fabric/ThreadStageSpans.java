package org.ps4java.launch;
/** Bounded thread-local spans. Worker-thread measurements do not depend on rendering.
 * No file I/O, waiting, scheduling change or per-block hook; errors never escape into the game. */
public final class ThreadStageSpans {
 private static final class Stack {final Object[] tokens=new Object[64];final int[] ids=new int[64];int depth,overflow;}
 private static final ThreadLocal<Stack> stacks=ThreadLocal.withInitial(Stack::new);
 public static void enter(int id,Object receiver,Object detail) {
  try{Stack s=stacks.get();if(s.depth==64){s.overflow++;return;}int at=s.depth++;s.ids[at]=id;s.tokens[at]=ChunkTimings.enter(id,receiver,detail);}catch(Throwable observationFailure){}
 }
 public static void exit(int id,Object result,Throwable failure) {
  try{Stack s=stacks.get();if(s.overflow>0){s.overflow--;return;}if(s.depth==0)return;
   int at=--s.depth;Object token=s.tokens[at];s.tokens[at]=null;
   if(s.ids[at]==id)ChunkTimings.exit(token,result,failure);
  }catch(Throwable observationFailure){}
 }
}
