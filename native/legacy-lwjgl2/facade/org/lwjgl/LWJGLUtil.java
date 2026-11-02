package org.lwjgl;
import java.nio.ByteBuffer;
import java.lang.reflect.*;
import java.util.*;
/** Compatibility utilities. Orbis is represented explicitly, never as desktop Linux. */
public final class LWJGLUtil {
 public static final int PLATFORM_LINUX=1,PLATFORM_MACOSX=2,PLATFORM_WINDOWS=3,PLATFORM_ORBIS=4;
 public static final String PLATFORM_LINUX_NAME="linux",PLATFORM_MACOSX_NAME="macosx",PLATFORM_WINDOWS_NAME="windows",PLATFORM_ORBIS_NAME="orbis";
 public static final ByteBuffer LWJGLIcon16x16=ByteBuffer.allocateDirect(0),LWJGLIcon32x32=ByteBuffer.allocateDirect(0);
 public static final boolean DEBUG=Boolean.getBoolean("org.lwjgl.util.Debug"),CHECKS=!Boolean.getBoolean("org.lwjgl.util.NoChecks");
 public LWJGLUtil(){}
 public static int getPlatform(){return PLATFORM_ORBIS;}public static String getPlatformName(){return PLATFORM_ORBIS_NAME;}
 public static String mapLibraryName(String lib){throw new UnsupportedOperationException("Legacy desktop native loading is unsupported on Orbis; use the linked LWJGL3 bridge");}
 public static String[] getLibraryPaths(String lib,String name,ClassLoader loader){throw new UnsupportedOperationException("No desktop native library paths exist on Orbis");}
 public static String[] getLibraryPaths(String lib,String[] names,ClassLoader loader){throw new UnsupportedOperationException("No desktop native library paths exist on Orbis");}
 public static boolean getPrivilegedBoolean(String s){return Boolean.getBoolean(s);}public static Integer getPrivilegedInteger(String s){return Integer.getInteger(s);}public static Integer getPrivilegedInteger(String s,int fallback){return Integer.getInteger(s,fallback);}
 public static void log(CharSequence s){System.err.println("[Orbis LWJGL2 bridge] "+s);}public static boolean isMacOSXEqualsOrBetterThan(int major,int minor){return false;}
 public interface TokenFilter{boolean accept(Field field,int value);}
 public static Map<Integer,String> getClassTokens(TokenFilter filter,Map<Integer,String> target,Class...types){return getClassTokens(filter,target,Arrays.asList(types));}
 public static Map<Integer,String> getClassTokens(TokenFilter filter,Map<Integer,String> target,Iterable<Class> types){if(target==null)target=new HashMap<>();for(Class t:types)for(Field f:t.getFields())try{if(f.getType()==int.class&&Modifier.isStatic(f.getModifiers())){int v=f.getInt(null);if(filter==null||filter.accept(f,v))target.put(v,f.getName());}}catch(IllegalAccessException ignored){}return target;}
 public static String toHexString(int value){return "0x"+Integer.toHexString(value).toUpperCase(Locale.ROOT);}
}
