import java.io.*;
import java.nio.file.*;
import java.nio.file.attribute.FileTime;
import java.util.*;
import java.util.concurrent.*;
import java.util.zip.*;
import java.lang.reflect.*;

public final class ArchivePoolReference {
 static final int COUNT=96;static final byte[][] content=new byte[COUNT][];
 static int[] census()throws Exception{var type=Class.forName("java.util.zip.OrbisZipArchive");var method=type.getDeclaredMethod("census");method.setAccessible(true);return (int[])method.invoke(null);}
 static int nativeSourceDescriptors()throws Exception{var type=Class.forName("java.util.zip.ZipFile$Source");var all=type.getDeclaredField("files");all.setAccessible(true);var handle=type.getDeclaredField("zfile");handle.setAccessible(true);int count=0;for(Object item:((Map<?,?>)all.get(null)).values())if(handle.get(item)!=null)count++;return count;}
 static byte[] bytes(int n){byte[] b=new byte[10000+n*37];new Random(n).nextBytes(b);return b;}
 static void check(boolean value){if(!value)throw new AssertionError();}
 public static void main(String[]args)throws Exception{
  Path root=Path.of(args[0]);Files.createDirectories(root);boolean pool=args[1].equals("pool");List<ZipFile> files=new ArrayList<>();
  for(int i=0;i<COUNT;i++){content[i]=bytes(i);Path path=root.resolve(i+".zip");try(var out=new ZipOutputStream(Files.newOutputStream(path))){out.setComment("archive "+i);out.putNextEntry(new ZipEntry("entry-\u00e9.bin"));out.write(content[i]);out.closeEntry();}files.add(new ZipFile(path.toFile()));}
  int retainedSources=nativeSourceDescriptors();if(pool)check(census()[0]==8&&census()[1]==8&&retainedSources==0);else check(census()[0]==0&&retainedSources>=COUNT);
  var executor=Executors.newFixedThreadPool(6);List<Future<?>> futures=new ArrayList<>();
  for(int thread=0;thread<6;thread++){final int index=thread;futures.add(executor.submit(()->{try{for(int pass=0;pass<6;pass++)for(int step=0;step<COUNT;step++){int i=(step*17+index*11)%COUNT;ZipFile zip=files.get(i);try(var in=zip.getInputStream(zip.getEntry("entry-\u00e9.bin"))){check(Arrays.equals(content[i],in.readAllBytes()));}check(zip.getComment().equals("archive "+i));}}catch(Exception e){throw new RuntimeException(e);}}));}
  for(var f:futures)f.get();executor.shutdown();check(executor.awaitTermination(10,TimeUnit.SECONDS));
  // Keep a stream alive while all other archive descriptors turn over.
  var first=files.get(0);var retained=first.getInputStream(first.getEntry("entry-\u00e9.bin"));check(retained.read()==(content[0][0]&255));
  for(int i=1;i<COUNT;i++)try(var in=files.get(i).getInputStream(files.get(i).getEntry("entry-\u00e9.bin"))){in.read();}
  check(Arrays.equals(Arrays.copyOfRange(content[0],1,content[0].length),retained.readAllBytes()));retained.close();
  if(pool){Files.setLastModifiedTime(root.resolve("0.zip"),FileTime.fromMillis(System.currentTimeMillis()+60000));
   for(int i=1;i<COUNT;i++)try(var in=files.get(i).getInputStream(files.get(i).getEntry("entry-\u00e9.bin"))){in.read();}
   try(var in=first.getInputStream(first.getEntry("entry-\u00e9.bin"))){in.readAllBytes();throw new AssertionError("Changed archive accepted");}catch(IOException expected){}
  }
  for(var zip:files)zip.close();check(census()[0]==0);
  try{first.getInputStream(new ZipEntry("entry-\u00e9.bin"));throw new AssertionError();}catch(IllegalStateException expected){}
  Path deleted=root.resolve("delete.zip");Files.copy(root.resolve("1.zip"),deleted);try(var zip=new ZipFile(deleted.toFile(),ZipFile.OPEN_READ|ZipFile.OPEN_DELETE)){check(Arrays.equals(content[1],zip.getInputStream(zip.getEntry("entry-\u00e9.bin")).readAllBytes()));}check(!Files.exists(deleted));
  System.out.println("ARCHIVE_POOL_PASS mode="+args[1]+" stockSourceDescriptors="+retainedSources+" archives=96 readers=6 exactBytes=true liveStreamsSurviveEviction=true changeRejected="+pool+" openDeletePreserved=true closedDescriptors="+census()[0]+" peakPooled="+census()[1]+" physicalPS4=false");
 }
}

