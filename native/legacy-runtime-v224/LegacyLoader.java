package org.ps4java.legacy;
import java.io.*;
import java.net.*;
import java.security.*;
import java.util.*;
import java.util.jar.*;
/** Legacy game, LWJGL2 and Forge dependencies are isolated from modern game/Fabric/LWJGL3. */
public final class LegacyLoader extends URLClassLoader {
 private static final ClassLoader PLATFORM=ClassLoader.getPlatformClassLoader();
 static{registerAsParallelCapable();}
 private final ClassLoader bridge;
 private final Map<URL,JarFile> classArchives=new LinkedHashMap<>();
 private long classArchiveOpens, classReads, classReadNs;
 private synchronized JarFile archive(URL url)throws IOException {
  JarFile jar=classArchives.get(url);if(jar!=null)return jar;
  if(classArchives.size()>=96)throw new IOException("Legacy class archive bound exceeded");
  if(!url.getProtocol().equals("file"))throw new IOException("Legacy classes must use verified local archives");
  try{jar=new JarFile(new File(url.toURI()),true);}catch(URISyntaxException e){throw new IOException("Invalid local archive URL",e);}
  classArchives.put(url,jar);classArchiveOpens++;return jar;
 }
 public synchronized String archiveMetrics(){return "archiveOpens="+classArchiveOpens+" liveArchives="+classArchives.size()+" classReads="+classReads+" classReadMs="+(classReadNs/1000000L);}
 @Override public void close()throws IOException{IOException error=null;try{super.close();}catch(IOException e){error=e;}synchronized(this){for(JarFile jar:classArchives.values())try{jar.close();}catch(IOException e){if(error==null)error=e;else error.addSuppressed(e);}classArchives.clear();}if(error!=null)throw error;}

 public LegacyLoader(URL[] urls,ClassLoader bridge){super(urls,PLATFORM);this.bridge=bridge;}
 private static boolean bridge(String n){return n.startsWith("org.ps4java.legacy.")||n.startsWith("org.lwjgl.system.")||n.startsWith("org.lwjgl.glfw.")||n.startsWith("org.lwjgl.stb.");}
 private static boolean parent(String n){return bridge(n)||n.startsWith("java.")||(n.startsWith("javax.")&&!n.startsWith("javax.vecmath."))||n.startsWith("jdk.")||n.startsWith("sun.")||n.startsWith("com.sun.")||n.startsWith("org.xml.sax.")||n.startsWith("org.w3c.dom.")||n.startsWith("org.ietf.jgss.");}
 @Override protected Class<?> loadClass(String n,boolean resolve)throws ClassNotFoundException{
  synchronized(getClassLoadingLock(n)){Class<?> c=findLoadedClass(n);if(c==null){if(parent(n)){c=bridge(n)?bridge.loadClass(n):PLATFORM.loadClass(n);}else c=findClass(n);}if(resolve)resolveClass(c);return c;}
 }
 @Override public URL getResource(String n){URL own=findResource(n);return own!=null?own:PLATFORM.getResource(n);}
 @Override public Enumeration<URL> getResources(String n)throws IOException{Enumeration<URL> own=findResources(n);List<URL> all=Collections.list(own);if(all.isEmpty())all.addAll(Collections.list(PLATFORM.getResources(n)));return Collections.enumeration(all);}
 @Override protected Class<?> findClass(String name)throws ClassNotFoundException{
  URL url=findResource(name.replace('.','/')+".class");if(url==null)throw new ClassNotFoundException(name);
  try{
   long begin=System.nanoTime();URLConnection connection=url.openConnection();connection.setUseCaches(false);byte[] bytes;CodeSource source;
   if(connection instanceof JarURLConnection){JarURLConnection j=(JarURLConnection)connection;JarFile jar=archive(j.getJarFileURL());JarEntry e=jar.getJarEntry(j.getEntryName());if(e==null)throw new IOException("Class entry disappeared");try(InputStream in=jar.getInputStream(e)){bytes=in.readNBytes(16*1024*1024+1);}source=new CodeSource(j.getJarFileURL(),e.getCertificates());}
   else{try(InputStream in=connection.getInputStream()){bytes=in.readNBytes(16*1024*1024+1);}source=new CodeSource(url,(java.security.cert.Certificate[])null);}
   if(bytes.length>16*1024*1024)throw new IOException("Legacy class exceeds bounds");
   synchronized(this){classReads++;classReadNs+=System.nanoTime()-begin;}
   bytes=LegacyClassMapping.transform(bytes);
   int dot=name.lastIndexOf('.');if(dot>0){String p=name.substring(0,dot);if(getDefinedPackage(p)==null)try{definePackage(p,null,null,null,null,null,null,null);}catch(IllegalArgumentException raced){if(getDefinedPackage(p)==null)throw raced;}}
   return defineClass(name,bytes,0,bytes.length,source);
  }catch(IOException|SecurityException e){throw new ClassNotFoundException(name,e);}
 }
}
