package org.ps4java.fabric;
import java.io.*;
import java.nio.*;
import java.nio.channels.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.zip.*;
import jdk.nio.zipfs.OrbisReadOnlyChannel;
/** Real ZipFS and file IO on PC, not a PS4 capacity or gameplay assertion. */
public final class ZipfsPoolReference {
 static final byte[] DATA=new byte[8193];
 static{for(int i=0;i<DATA.length;i++)DATA[i]=(byte)(i*29+7);}
 static void jar(Path p)throws Exception{try(ZipOutputStream z=new ZipOutputStream(Files.newOutputStream(p,StandardOpenOption.CREATE_NEW))){z.putNextEntry(new ZipEntry("assets/test/payload.bin"));z.write(DATA);z.closeEntry();z.putNextEntry(new ZipEntry("fabric.mod.json"));z.write("{\"id\":\"reference\"}".getBytes());z.closeEntry();}}
 static void read(FileSystem fs)throws Exception{if(!Arrays.equals(Files.readAllBytes(fs.getPath("/assets/test/payload.bin")),DATA))throw new AssertionError("Resource bytes changed");}
 public static void main(String[]args)throws Exception{
  Path root=Path.of(args[0]);Files.createDirectories(root);boolean pooled=args[1].equals("pool");List<Path> jars=new ArrayList<>();List<FileSystem> systems=new ArrayList<>();
  for(int i=0;i<96;i++){Path p=root.resolve("mod-"+i+".jar");jar(p);jars.add(p);systems.add(FileSystems.newFileSystem(p,pooled?Map.of("orbis.readOnlyPool",true):Map.of()));}
  if(pooled){for(FileSystem fs:systems)if(!fs.isReadOnly())throw new AssertionError("Writable resource FS");}
  for(FileSystem fs:systems)read(fs);
  ExecutorService executor=Executors.newFixedThreadPool(6);
  try{List<Future<?>> tasks=new ArrayList<>();for(int t=0;t<6;t++){final int worker=t;tasks.add(executor.submit(()->{try{for(int i=0;i<192;i++)read(systems.get((i*17+worker)%systems.size()));}catch(Exception e){throw new RuntimeException(e);}}));}for(Future<?> f:tasks)f.get();}finally{executor.shutdown();}
  if(pooled){
   try{Files.writeString(systems.get(0).getPath("/new-file.txt"),"denied");throw new AssertionError("Write accepted");}catch(ReadOnlyFileSystemException expected){}
   try{FileSystems.newFileSystem(root.resolve("missing.jar"),Map.of("orbis.readOnlyPool",true,"create",true));throw new AssertionError("Create accepted");}catch(IllegalArgumentException expected){}
   if(Files.exists(root.resolve("missing.jar")))throw new AssertionError("Create had side effect");
   Path source=jars.get(0);Files.writeString(source,"changed",StandardOpenOption.APPEND);
   try{read(systems.get(0));throw new AssertionError("Changed archive accepted");}catch(IOException expected){}
   try(OrbisReadOnlyChannel ch=new OrbisReadOnlyChannel(jars.get(1))){ch.position(ch.size());if(ch.read(ByteBuffer.allocate(0))!=0||ch.read(ByteBuffer.allocate(1))!=-1)throw new AssertionError("EOF");try{ch.write(ByteBuffer.wrap(new byte[1]));throw new AssertionError("Channel write");}catch(NonWritableChannelException expected){}ch.close();try{ch.read(ByteBuffer.allocate(1));throw new AssertionError("Closed read");}catch(ClosedChannelException expected){}}
   String state=OrbisReadOnlyChannel.diagnostics();if(!state.contains("\"peak\":8")||!state.contains("\"broken\":false"))throw new AssertionError(state);
   System.out.println("POOLED_CHANNELS "+state);
  }else{
   // Every stock mounted filesystem retains its actual independent channel.
   int retained=0;var field=systems.get(0).getClass().getDeclaredField("ch");field.setAccessible(true);for(FileSystem fs:systems)if(((SeekableByteChannel)field.get(fs)).isOpen())retained++;
   if(retained!=96)throw new AssertionError("Unexpected stock descriptor model");System.out.println("STOCK_RETAINED_CHANNELS "+retained);
  }
  for(FileSystem fs:systems)fs.close();
  // Writable/default mode still performs normal atomic ZIP updates.
  Path writable=root.resolve("writable.zip");try(FileSystem fs=FileSystems.newFileSystem(writable,Map.of("create",true))){Files.writeString(fs.getPath("/normal.txt"),"unchanged");}
  try(FileSystem fs=FileSystems.newFileSystem(writable,Map.of())){if(!Files.readString(fs.getPath("/normal.txt")).equals("unchanged"))throw new AssertionError("Stock ZIP update regressed");}
  if(pooled&&!OrbisReadOnlyChannel.diagnostics().contains("\"pooled\":0"))throw new AssertionError("Pool leak after close");
  System.out.println("ZIPFS_POOL_REFERENCE_PASS mode="+args[1]+" realArchives=96 concurrency=6 contentExact=true writesDenied="+pooled+" archiveMutationRejected="+pooled+" normalWritableZipPreserved=true physicalPS4=false");
 }
}
