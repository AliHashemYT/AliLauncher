import java.awt.*;
import java.awt.geom.*;
import java.io.*;
import java.util.*;
public final class HeadlessGeometryReference {
 static long sum;static void add(Object x){sum=sum*31+String.valueOf(x).hashCode();}
 static Object copy(Object value)throws Exception {ByteArrayOutputStream b=new ByteArrayOutputStream();try(ObjectOutputStream o=new ObjectOutputStream(b)){o.writeObject(value);}try(ObjectInputStream i=new ObjectInputStream(new ByteArrayInputStream(b.toByteArray()))){return i.readObject();}}
 public static void main(String[] args)throws Exception {
  Random r=new Random(74072);
  for(int i=0;i<3000;i++){
   int x=r.nextInt(),y=r.nextInt(),w=r.nextInt(4096)-100,h=r.nextInt(4096)-100;
   Dimension d=new Dimension(w,h);Point p=new Point(x,y);Rectangle a=new Rectangle(p,d),b=new Rectangle(x/2,y/2,h,w);Insets in=new Insets(x,y,w,h);
   add(d);add(d.hashCode());add(d.equals(copy(d)));add(d.clone());d.setSize(w+.2,h-.8);add(d);
   add(p);p.translate(21,-37);add(p);add(p.clone());add(p.equals(copy(p)));
   add(a);add(a.getBounds());add(a.getBounds2D());add(a.getLocation());add(a.getSize());add(a.contains(x,y));add(a.intersects(b));add(a.intersection(b));add(a.union(b));add(a.createIntersection(b));add(a.createUnion(b));add(a.outcode(x,y));add(a.intersectsLine(x,y,(double)x+100,(double)y+100));
   Rectangle clone=(Rectangle)a.clone();add(clone.equals(a));add(a.equals(copy(a)));a.grow(11,17);a.translate(-12,35);a.add(p);a.add(b);a.setBounds(clone);a.setLocation(p);a.setSize(d);add(a);a.setRect(x+.3,y+.6,w+.8,h+.2);add(a);
   PathIterator it=a.getPathIterator(AffineTransform.getScaleInstance(.5,.25));double[] coords=new double[6];while(!it.isDone()){add(it.currentSegment(coords));for(double c:coords)add(c);it.next();}
   add(in);add(in.clone());add(in.equals(copy(in)));in.set(h,w,y,x);add(in.hashCode());
  }
  for(double x:new double[]{Double.NaN,Double.POSITIVE_INFINITY,Double.NEGATIVE_INFINITY,1.5,-1.5}){Dimension d=new Dimension();d.setSize(x,-x);add(d);Rectangle a=new Rectangle();a.setRect(x,-x,x,x);add(a);}
  System.out.println("HEADLESS_GEOMETRY_MATH_PASS checksum="+sum+" samples=3000");
 }
}
