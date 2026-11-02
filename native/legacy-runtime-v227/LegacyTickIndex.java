package org.ps4java.legacy;
import java.util.*;
import java.lang.invoke.*;
import java.lang.reflect.*;
/** Original ordered tick set, with an auxiliary spatial index for chunk-save queries. */
public final class LegacyTickIndex extends TreeSet<Object>{
 private static final long serialVersionUID=1L;
 private final Map<Long,Set<Object>> buckets=new HashMap<>();private final Set<Object> mutablePositions=Collections.newSetFromMap(new IdentityHashMap<>());private long revision;
 private static final ClassValue<Access> ACCESS=new ClassValue<>(){protected Access computeValue(Class<?> c){return new Access(c);}};
 private static final class Access{
  final MethodHandle pos,x,z;final Class<?> positionType;
  Access(Class<?> c){try{Field f=c.getField("field_180282_a");pos=MethodHandles.publicLookup().unreflectGetter(f);Class<?> p=f.getType();positionType=p;x=MethodHandles.publicLookup().unreflect(p.getMethod("func_177958_n"));z=MethodHandles.publicLookup().unreflect(p.getMethod("func_177952_p"));}catch(ReflectiveOperationException e){throw new IllegalStateException("Unreviewed scheduled tick entry",e);}}
  boolean immutableBasePosition(Object entry){try{return pos.invoke(entry).getClass()==positionType;}catch(Throwable e){throw new IllegalStateException("Tick index position type failed",e);}}
  long key(Object entry){try{Object p=pos.invoke(entry);return keyOf((int)x.invoke(p)>>4,(int)z.invoke(p)>>4);}catch(Throwable e){throw new IllegalStateException("Tick index position failed",e);}}
 }
 static long keyOf(int x,int z){return ((long)x<<32)^(z&0xffffffffL);}
 private void index(Object e){Access a=ACCESS.get(e.getClass());if(!a.immutableBasePosition(e)){mutablePositions.add(e);return;}long k=a.key(e);buckets.computeIfAbsent(k,v->Collections.newSetFromMap(new IdentityHashMap<>())).add(e);}
 private void unindex(Object e){if(mutablePositions.remove(e))return;long k=ACCESS.get(e.getClass()).key(e);Set<Object>b=buckets.get(k);if(b!=null){b.remove(e);if(b.isEmpty())buckets.remove(k);}}
 @Override public boolean add(Object e){if(!super.add(e))return false;try{index(e);}catch(RuntimeException error){super.remove(e);throw error;}revision++;return true;}
 @Override public boolean addAll(Collection<?> values){boolean changed=false;for(Object e:values)changed|=add(e);return changed;}
 @Override public boolean remove(Object e){Object actual=ceiling(e);if(actual==null||compare(actual,e)!=0)return false;if(!super.remove(actual))throw new ConcurrentModificationException();unindex(actual);revision++;return true;}
 @SuppressWarnings("unchecked")private int compare(Object a,Object b){Comparator<Object> c=comparator();return c!=null?c.compare(a,b):((Comparable<Object>)a).compareTo(b);}
 @Override public void clear(){super.clear();buckets.clear();mutablePositions.clear();revision++;}
 @Override public Iterator<Object> iterator(){return wrapped(super.iterator());}
 @Override public Iterator<Object> descendingIterator(){return wrapped(super.descendingIterator());}
 private Iterator<Object> wrapped(Iterator<Object> i){return new Iterator<>(){Object current;public boolean hasNext(){return i.hasNext();}public Object next(){return current=i.next();}public void remove(){i.remove();unindex(current);revision++;}};}
 @Override public Object pollFirst(){if(isEmpty())return null;Object e=first();remove(e);return e;}
 @Override public Object pollLast(){if(isEmpty())return null;Object e=last();remove(e);return e;}
 @Override public Object clone(){LegacyTickIndex copy=new LegacyTickIndex();copy.addAll(this);return copy;}
 public static Iterator<?> query(TreeSet<?> original,Object box){
  if(!(original instanceof LegacyTickIndex index))return original.iterator();
  try{Class<?> c=box.getClass();return index.query(c.getField("field_78897_a").getInt(box),c.getField("field_78896_c").getInt(box),c.getField("field_78893_d").getInt(box),c.getField("field_78892_f").getInt(box));}
  catch(ReflectiveOperationException e){throw new IllegalStateException("Unreviewed tick save bounds",e);}
 }
 public Iterator<Object> query(int minX,int minZ,int maxX,int maxZ){
  // Original function tests max bounds exclusively. Preserve its exact filter.
  if(minX>=maxX||minZ>=maxZ)return Collections.emptyIterator();
  int a=minX>>4,b=minZ>>4,c=(maxX-1)>>4,d=(maxZ-1)>>4;
  if((long)c-a>32||(long)d-b>32)return iterator();
  ArrayList<Object> selected=new ArrayList<>(mutablePositions);
  for(int x=a;x<=c;x++)for(int z=b;z<=d;z++){Set<Object>s=buckets.get(keyOf(x,z));if(s!=null)selected.addAll(s);}
  selected.sort(this::compare);long expected=revision;
  return new Iterator<>(){final Iterator<Object> i=selected.iterator();Object current;long seen=expected;boolean removable;
   private void valid(){if(seen!=revision)throw new ConcurrentModificationException();}
   public boolean hasNext(){valid();return i.hasNext();}public Object next(){valid();current=i.next();removable=true;return current;}
   public void remove(){valid();if(!removable)throw new IllegalStateException();LegacyTickIndex.this.remove(current);seen=revision;removable=false;}
  };
 }
}
