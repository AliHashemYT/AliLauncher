package org.ps4java.legacy.reference;
import java.io.*;
import java.util.*;
import org.ps4java.legacy.headless.Dimension;
public final class HeadlessDimensionReference {
 public static void main(String[] args)throws Exception {
  for(int w:new int[]{0,1,720,1080,-3,Integer.MAX_VALUE,Integer.MIN_VALUE})for(int h:new int[]{0,1,900,1920,-5,Integer.MAX_VALUE,Integer.MIN_VALUE}){
   Dimension d=new Dimension(w,h);java.awt.Dimension a=new java.awt.Dimension(w,h);
   if(d.getWidth()!=a.getWidth()||d.getHeight()!=a.getHeight()||d.hashCode()!=a.hashCode())throw new AssertionError();
   if(!d.equals(d.getSize())||!d.equals(d.clone())||d.equals(null)||d.equals(new Object()))throw new AssertionError();
   HashSet<Dimension> set=new HashSet<>();set.add(d);set.add(new Dimension(d));if(set.size()!=1)throw new AssertionError();
   for(double x:new double[]{-1.5,0,1.5,Double.NaN,Double.POSITIVE_INFINITY,Double.NEGATIVE_INFINITY}){
    d.setSize(x,-x);a.setSize(x,-x);if(d.width!=a.width||d.height!=a.height)throw new AssertionError();
   }
   d.setSize(w,h);Dimension copy=new Dimension();copy.setSize(d);if(!copy.equals(d))throw new AssertionError();
   ByteArrayOutputStream bytes=new ByteArrayOutputStream();try(ObjectOutputStream out=new ObjectOutputStream(bytes)){out.writeObject(d);}
   try(ObjectInputStream in=new ObjectInputStream(new ByteArrayInputStream(bytes.toByteArray()))){if(!d.equals(in.readObject()))throw new AssertionError();}
  }
  System.out.println("HEADLESS_DIMENSION_VALUES_PASS constructors_rounding_hash_equals_clone_serialization");
 }
}
