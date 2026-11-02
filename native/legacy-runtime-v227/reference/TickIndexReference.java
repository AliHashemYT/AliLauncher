import java.util.*;import org.ps4java.legacy.LegacyTickIndex;
public final class TickIndexReference{
 public static class Pos{final int x,z;Pos(int x,int z){this.x=x;this.z=z;}public int func_177958_n(){return x;}public int func_177952_p(){return z;}}
 public static final class MovingPos extends Pos{int a,b;MovingPos(int x,int z){super(x,z);a=x;b=z;}public int func_177958_n(){return a;}public int func_177952_p(){return b;}}
 public static final class Entry implements Comparable<Entry>{public final Pos field_180282_a;final long time,id;Entry(int x,int z,long t,long i){this(new Pos(x,z),t,i);}Entry(Pos p,long t,long i){field_180282_a=p;time=t;id=i;}public int compareTo(Entry e){int c=Long.compare(time,e.time);return c!=0?c:Long.compare(id,e.id);}}
 private static void check(boolean b){if(!b)throw new AssertionError();}
 private static List<Object> query(Iterator<?> i,int x,int z,boolean remove){List<Object> result=new ArrayList<>();while(i.hasNext()){Entry e=(Entry)i.next();Pos p=e.field_180282_a;if(p.func_177958_n()>=x&&p.func_177958_n()<x+20&&p.func_177952_p()>=z&&p.func_177952_p()<z+20){result.add(e);if(remove)i.remove();}}return result;}
 public static void main(String[]args){Random r=new Random(189227);TreeSet<Object> original=new TreeSet<>();LegacyTickIndex fixed=new LegacyTickIndex();for(int i=0;i<120000;i++){Entry e=new Entry(r.nextInt(4096)-2048,r.nextInt(4096)-2048,r.nextInt(5000),i);original.add(e);fixed.add(e);}check(original.equals(fixed));
  int[][] queries=new int[300][2];for(int[]q:queries){q[0]=r.nextInt(4096)-2048;q[1]=r.nextInt(4096)-2048;}
  for(int[]q:queries)check(query(original.iterator(),q[0],q[1],false).equals(query(fixed.query(q[0],q[1],q[0]+20,q[1]+20),q[0],q[1],false)));
  long a=System.nanoTime();for(int[]q:queries)query(original.iterator(),q[0],q[1],false);long b=System.nanoTime();for(int[]q:queries)query(fixed.query(q[0],q[1],q[0]+20,q[1]+20),q[0],q[1],false);long c=System.nanoTime();
  for(int[]q:queries)check(query(original.iterator(),q[0],q[1],true).equals(query(fixed.query(q[0],q[1],q[0]+20,q[1]+20),q[0],q[1],true)));check(original.equals(fixed));
  check(fixed.pollFirst()==original.pollFirst());check(fixed.pollLast()==original.pollLast());LegacyTickIndex copy=(LegacyTickIndex)fixed.clone();check(copy.equals(fixed));copy.clear();copy.addAll(fixed);check(copy.equals(fixed));
  Iterator<Object> iter=fixed.iterator();Object e=iter.next();iter.remove();original.remove(e);check(fixed.equals(original));Iterator<Object> slice=fixed.query(-2048,-2048,2048,2048);Entry extra=new Entry(1,1,9000,999999);fixed.add(extra);original.add(extra);boolean fail=false;try{slice.next();}catch(ConcurrentModificationException expected){fail=true;}check(fail);
  MovingPos mutable=new MovingPos(-200,-200);Entry movable=new Entry(mutable,999999,1234567);original.add(movable);fixed.add(movable);mutable.a=4;mutable.b=5;check(query(original.iterator(),0,0,false).equals(query(fixed.query(0,0,20,20),0,0,false)));check(fixed.remove(movable));original.remove(movable);
  fixed.clear();check(fixed.isEmpty()&&!fixed.query(-20,-20,20,20).hasNext());
  System.out.println("TICK_INDEX_PASS entries=120000 queries=300 originalMs="+(b-a)/1000000.0+" indexedMs="+(c-b)/1000000.0+" ordered_identical=true removal_addAll_clone_poll_negative_bounds_failfast_mutable_position_fallback=true PC_SYNTHETIC_NOT_PS4_SPEEDUP=true");
 }
}
