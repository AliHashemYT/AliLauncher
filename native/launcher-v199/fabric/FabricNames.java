package org.ps4java.launch;
import java.lang.reflect.*;
import java.util.*;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.MappingResolver;
/** Reflective observer names follow production Fabric's namespace; vanilla stays unchanged.
 * No class bytes, world data or algorithms are changed by these reflection lookups. */
public final class FabricNames {
 private static volatile MappingResolver mapping;
 public static boolean enabled(){return mapping!=null;}
 public static void initialize(){MappingResolver next=FabricLoader.getInstance().getMappingResolver();if(!next.getCurrentRuntimeNamespace().equals("intermediary"))throw new IllegalStateException("Unexpected namespace");mapping=next;}
 public static String className(String official){MappingResolver m=mapping;return m==null?official:m.mapClassName("official",official);}
 public static String officialName(String runtime){MappingResolver m=mapping;return m==null?runtime:m.unmapClassName("official",runtime);}
 public static String name(Object instance){return officialName(instance.getClass().getName());}
 public static String methodName(String officialOwner,String original,String descriptor){MappingResolver m=mapping;return m==null?original:m.mapMethodName("official",officialOwner,original,descriptor);}
 private static String descriptor(Class<?> type){
  if(type.isArray())return "["+descriptor(type.getComponentType());
  if(!type.isPrimitive())return "L"+officialName(type.getName()).replace('.','/')+";";
  if(type==void.class)return "V";if(type==boolean.class)return "Z";if(type==byte.class)return "B";if(type==char.class)return "C";
  if(type==short.class)return "S";if(type==int.class)return "I";if(type==long.class)return "J";if(type==float.class)return "F";if(type==double.class)return "D";throw new AssertionError();
 }
 private static String descriptor(Method method){StringBuilder b=new StringBuilder("(");for(Class<?> arg:method.getParameterTypes())b.append(descriptor(arg));return b.append(")").append(descriptor(method.getReturnType())).toString();}
 public static Method getMethod(Class<?> type,String original,Class<?>... args)throws NoSuchMethodException{
  MappingResolver m=mapping;if(m==null)return type.getMethod(original,args);
  for(Method method:type.getMethods())if(Arrays.equals(method.getParameterTypes(),args)&&m.mapMethodName("official",officialName(method.getDeclaringClass().getName()),original,descriptor(method)).equals(method.getName()))return method;
  throw new NoSuchMethodException(officialName(type.getName())+"."+original);
 }
 public static Method getDeclaredMethod(Class<?> type,String original,Class<?>... args)throws NoSuchMethodException{
  MappingResolver m=mapping;if(m==null)return type.getDeclaredMethod(original,args);
  for(Method method:type.getDeclaredMethods())if(Arrays.equals(method.getParameterTypes(),args)&&m.mapMethodName("official",officialName(method.getDeclaringClass().getName()),original,descriptor(method)).equals(method.getName()))return method;
  throw new NoSuchMethodException(officialName(type.getName())+"."+original);
 }
 public static Field getField(Class<?> type,String original)throws NoSuchFieldException{
  MappingResolver m=mapping;if(m==null)return type.getField(original);
  for(Field field:type.getFields())if(m.mapFieldName("official",officialName(field.getDeclaringClass().getName()),original,descriptor(field.getType())).equals(field.getName()))return field;
  throw new NoSuchFieldException(officialName(type.getName())+"."+original);
 }
 public static Field getDeclaredField(Class<?> type,String original)throws NoSuchFieldException{
  MappingResolver m=mapping;if(m==null)return type.getDeclaredField(original);
  for(Field field:type.getDeclaredFields())if(m.mapFieldName("official",officialName(field.getDeclaringClass().getName()),original,descriptor(field.getType())).equals(field.getName()))return field;
  throw new NoSuchFieldException(officialName(type.getName())+"."+original);
 }
}
