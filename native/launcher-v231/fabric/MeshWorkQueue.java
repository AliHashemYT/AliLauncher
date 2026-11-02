package org.ps4java.launch;

import java.lang.reflect.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicLong;

/** Task-level priority only. Original Sodium jobs, futures and resource owners are retained. */
public final class MeshWorkQueue<E> extends AbstractCollection<E> implements Deque<E> {
 private record Job<E>(E value,long queued) {}
 private final ArrayDeque<Job<E>> edits=new ArrayDeque<>(),background=new ArrayDeque<>();
 private int editBurst;
 private static final AtomicLong urgentAdded=new AtomicLong(),normalAdded=new AtomicLong(),taken=new AtomicLong(),waitNs=new AtomicLong(),maxWaitNs=new AtomicLong(),classificationErrors=new AtomicLong();
 private interface Check {boolean urgent(Object job)throws ReflectiveOperationException;}
 private static final Check ORDINARY=job->false;
 private static final ClassValue<Check> taskChecks=new ClassValue<>() {
  protected Check computeValue(Class<?> type){
   if(!Set.of("me.jellysquid.mods.sodium.client.render.chunk.tasks.ChunkRenderRebuildTask","me.jellysquid.mods.sodium.client.render.chunk.tasks.ChunkRenderEmptyBuildTask").contains(type.getName()))return ORDINARY;
   try{Field render=type.getDeclaredField("render");render.setAccessible(true);Method pending=render.getType().getMethod("getPendingUpdate");return task->{Object update=pending.invoke(render.get(task));return update instanceof Enum<?> e&&e.name().equals("IMPORTANT_REBUILD");};}
   catch(ReflectiveOperationException unavailable){classificationErrors.incrementAndGet();return ORDINARY;}
  }
 };
 private static final ClassValue<Check> checks=new ClassValue<>() {
  protected Check computeValue(Class<?> type) {
   // This queue is injected only into the exact pinned Sodium ChunkBuilder class.
   if(!type.getName().equals("me.jellysquid.mods.sodium.client.render.chunk.compile.ChunkBuilder$WrappedTask"))return ORDINARY;
   try {
    Field task=type.getDeclaredField("task");task.setAccessible(true);
    return job->{Object value=task.get(job);return value!=null&&taskChecks.get(value.getClass()).urgent(value);};
   }catch(ReflectiveOperationException unavailable){classificationErrors.incrementAndGet();return ORDINARY;}
  }
 };
 public static Deque<?> create(){return StreamingPolicy.priorityEdits()?new MeshWorkQueue<>():new java.util.concurrent.ConcurrentLinkedDeque<>();}
 private record BuilderFields(Field queue,Field limit){}
 private static final ClassValue<BuilderFields> builders=new ClassValue<>(){protected BuilderFields computeValue(Class<?> type){try{Field queue=type.getDeclaredField("buildQueue"),limit=type.getDeclaredField("limitThreads");queue.setAccessible(true);limit.setAccessible(true);return new BuilderFields(queue,limit);}catch(ReflectiveOperationException failure){throw new IllegalStateException("Unknown pinned Sodium builder",failure);}}};
 /** At most one extra queued edit beyond the existing background budget, never an unbounded bypass. */
 public static int editBudget(int upstream,Object kind,Object builder){
  if(upstream!=0||!StreamingPolicy.priorityEdits()||!(kind instanceof Enum<?> e)||!e.name().equals("IMPORTANT_REBUILD"))return upstream;
  try{BuilderFields fields=builders.get(builder.getClass());Object raw=fields.queue.get(builder);if(raw instanceof MeshWorkQueue<?> queue)synchronized(queue){return queue.edits.isEmpty()&&queue.size()<=fields.limit.getInt(builder)?1:0;}}
  catch(ReflectiveOperationException unavailable){classificationErrors.incrementAndGet();}
  return upstream;
 }
 @Override public boolean add(E value){Objects.requireNonNull(value);boolean urgent=false;try{urgent=checks.get(value.getClass()).urgent(value);}catch(ReflectiveOperationException unavailable){classificationErrors.incrementAndGet();}return offerClassified(value,urgent);}
 synchronized boolean offerClassified(E value,boolean urgent){Objects.requireNonNull(value);(urgent?edits:background).addLast(new Job<>(value,System.nanoTime()));(urgent?urgentAdded:normalAdded).incrementAndGet();return true;}
 private Job<E> first(){return !edits.isEmpty()&&(background.isEmpty()||editBurst<4)?edits.peekFirst():background.peekFirst();}
 @Override public synchronized E pollFirst(){Job<E> next=first();if(next==null)return null;if(!edits.isEmpty()&&next==edits.peekFirst()){edits.removeFirst();editBurst++;}else{background.removeFirst();editBurst=0;}long ns=Math.max(0,System.nanoTime()-next.queued);taken.incrementAndGet();waitNs.addAndGet(ns);maxWaitNs.accumulateAndGet(ns,Math::max);return next.value;}
 @Override public synchronized E peekFirst(){Job<E> next=first();return next==null?null:next.value;}
 @Override public synchronized E pollLast(){Job<E> next=!background.isEmpty()?background.pollLast():edits.pollLast();return next==null?null:next.value;}
 @Override public synchronized E peekLast(){Job<E> next=!background.isEmpty()?background.peekLast():edits.peekLast();return next==null?null:next.value;}
 @Override public synchronized int size(){return edits.size()+background.size();}
 @Override public synchronized void clear(){edits.clear();background.clear();editBurst=0;}
 @Override public synchronized boolean removeFirstOccurrence(Object value){return remove(edits,value,false)||remove(background,value,false);}
 @Override public synchronized boolean removeLastOccurrence(Object value){return remove(background,value,true)||remove(edits,value,true);}
 private boolean remove(ArrayDeque<Job<E>> queue,Object value,boolean reverse){Iterator<Job<E>> it=reverse?queue.descendingIterator():queue.iterator();while(it.hasNext())if(Objects.equals(it.next().value,value)){it.remove();return true;}return false;}
 @Override public synchronized Iterator<E> iterator(){ArrayList<E> snapshot=new ArrayList<>();for(Job<E> job:edits)snapshot.add(job.value);for(Job<E> job:background)snapshot.add(job.value);return Collections.unmodifiableList(snapshot).iterator();}
 @Override public synchronized Iterator<E> descendingIterator(){ArrayList<E> snapshot=new ArrayList<>();iterator().forEachRemaining(snapshot::add);Collections.reverse(snapshot);return Collections.unmodifiableList(snapshot).iterator();}
 @Override public boolean offer(E value){return add(value);}
 @Override public boolean offerFirst(E value){synchronized(this){background.addFirst(new Job<>(Objects.requireNonNull(value),System.nanoTime()));}return true;}
 @Override public boolean offerLast(E value){return offerClassified(value,false);}
 @Override public void addFirst(E value){offerFirst(value);}
 @Override public void addLast(E value){offerLast(value);}
 @Override public E poll(){return pollFirst();}
 @Override public E peek(){return peekFirst();}
 @Override public E remove(){return removeFirst();}
 @Override public E element(){return getFirst();}
 @Override public E removeFirst(){E value=pollFirst();if(value==null)throw new NoSuchElementException();return value;}
 @Override public E removeLast(){E value=pollLast();if(value==null)throw new NoSuchElementException();return value;}
 @Override public E getFirst(){E value=peekFirst();if(value==null)throw new NoSuchElementException();return value;}
 @Override public E getLast(){E value=peekLast();if(value==null)throw new NoSuchElementException();return value;}
 @Override public boolean remove(Object value){return removeFirstOccurrence(value);}
 @Override public void push(E value){addFirst(value);}
 @Override public E pop(){return removeFirst();}
 public static String snapshot(){return "{\"urgentAdded\":"+urgentAdded.get()+",\"normalAdded\":"+normalAdded.get()+",\"dequeued\":"+taken.get()+",\"summedQueueWaitNs\":"+waitNs.get()+",\"maxQueueWaitNs\":"+maxWaitNs.get()+",\"classificationErrors\":"+classificationErrors.get()+",\"maxConsecutiveUrgentWithBackground\":4,\"runningTasksPreempted\":false}";}
}
