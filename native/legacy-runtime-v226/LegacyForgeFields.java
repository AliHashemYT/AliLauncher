package org.ps4java.legacy;
import java.lang.reflect.*;
/** Java17 reflection for explicit Forge object holders; never mutates VM field metadata. */
public final class LegacyForgeFields {
 private LegacyForgeFields(){}
 public static Field accessor(Field field,boolean override){
  int mods=field.getModifiers();String owner=field.getDeclaringClass().getName();
  if(!Modifier.isStatic(mods)||Modifier.isFinal(mods)||field.getType().isPrimitive()||owner.startsWith("java.")||owner.startsWith("jdk."))throw new IllegalArgumentException("Unadapted or unsafe Forge object holder: "+field);
  field.setAccessible(true);return field;
 }
 public static int modifiers(Field field){return field.getModifiers()|(field.isAnnotationPresent(WasFinalHolder.class)?Modifier.FINAL:0);}
 public static void setHolder(Field field,Object receiver,Object value)throws IllegalAccessException{
  if(receiver!=null)throw new IllegalArgumentException("Only preadapted static Forge holders are supported");
  accessor(field,false).set(null,value);
 }
}
