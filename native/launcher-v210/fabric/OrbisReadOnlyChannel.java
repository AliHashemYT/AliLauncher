/* Copyright (c) 2026 OrbisCraft contributors.
 * SPDX-License-Identifier: GPL-2.0-only WITH Classpath-exception-2.0
 */
package jdk.nio.zipfs;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.*;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.nio.file.attribute.FileTime;
import java.util.*;

/** Read-only, seekable mod-JAR access with a process-wide bounded descriptor pool.
 * Every read owns the pool lock through positioning and IO. No descriptor is
 * evicted while in use. World files and writable ZIP files do not use this path.
 */
public final class OrbisReadOnlyChannel implements SeekableByteChannel {
 private static final int LIMIT=8;
 private static final LinkedHashMap<Path,Entry> POOL=new LinkedHashMap<>(16,.75f,true);
 private static boolean broken;
 private static long opens,evictions,reads;private static int peak;
 private static final class Identity {
  final long size;final FileTime modified;final Object key;
  Identity(Path path)throws IOException{
   BasicFileAttributes a=Files.readAttributes(path,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);
   if(!a.isRegularFile())throw new IOException("Mod archive is not a regular file");
   size=a.size();modified=a.lastModifiedTime();key=a.fileKey();
  }
  boolean same(Identity b){return size==b.size&&modified.equals(b.modified)&&Objects.equals(key,b.key);}
 }
 private static final class Entry {
  final FileChannel channel;final Identity identity;
  Entry(FileChannel channel,Identity identity){this.channel=channel;this.identity=identity;}
 }
 private final Path path;private final Identity identity;
 private long position;private boolean open=true;
 public OrbisReadOnlyChannel(Path supplied)throws IOException{
  path=supplied.toRealPath();identity=new Identity(path);
  // Fail immediately when inaccessible, as the stock ZipFS constructor does.
  synchronized(POOL){checkPool();acquire();}
 }
 private static void checkPool()throws IOException{if(broken)throw new IOException("Read-only archive pool close failed; restart required");}
 private static void closeEntry(Entry entry)throws IOException{
  try{entry.channel.close();}catch(IOException failure){broken=true;throw failure;}
 }
 private void unchanged()throws IOException{
  if(!identity.same(new Identity(path)))throw new IOException("Mod archive changed while mounted; restart required");
 }
 private FileChannel acquire()throws IOException{
  checkPool();unchanged();Entry found=POOL.get(path);
  if(found!=null&&found.identity.same(identity))return found.channel;
  if(found!=null){POOL.remove(path);closeEntry(found);}
  if(POOL.size()>=LIMIT){Iterator<Entry> it=POOL.values().iterator();Entry oldest=it.next();it.remove();closeEntry(oldest);evictions++;}
  FileChannel ch=FileChannel.open(path,StandardOpenOption.READ);
  try{unchanged();}catch(IOException changed){try{ch.close();}catch(IOException close){broken=true;changed.addSuppressed(close);}throw changed;}
  POOL.put(path,new Entry(ch,identity));opens++;peak=Math.max(peak,POOL.size());return ch;
 }
 private void checkOpen()throws ClosedChannelException{if(!open)throw new ClosedChannelException();}
 @Override public synchronized int read(ByteBuffer destination)throws IOException{
  checkOpen();Objects.requireNonNull(destination);if(!destination.hasRemaining())return 0;
  synchronized(POOL){FileChannel ch=acquire();ch.position(position);int n=ch.read(destination);if(n>0)position+=n;reads++;return n;}
 }
 @Override public synchronized int write(ByteBuffer source)throws IOException{checkOpen();throw new NonWritableChannelException();}
 @Override public synchronized long position()throws IOException{checkOpen();return position;}
 @Override public synchronized SeekableByteChannel position(long n)throws IOException{checkOpen();if(n<0)throw new IllegalArgumentException("Negative position");position=n;return this;}
 @Override public synchronized long size()throws IOException{checkOpen();synchronized(POOL){checkPool();unchanged();return identity.size;}}
 @Override public synchronized SeekableByteChannel truncate(long n)throws IOException{checkOpen();throw new NonWritableChannelException();}
 @Override public synchronized boolean isOpen(){return open;}
 @Override public synchronized void close()throws IOException{
  if(!open)return;open=false;synchronized(POOL){Entry e=POOL.remove(path);if(e!=null)closeEntry(e);}
 }
 /** No filenames or account data. Used only by bounded diagnostics/tests. */
 public static String diagnostics(){synchronized(POOL){return "{\"capacity\":"+LIMIT+",\"pooled\":"+POOL.size()+",\"peak\":"+peak+",\"opens\":"+opens+",\"evictions\":"+evictions+",\"reads\":"+reads+",\"broken\":"+broken+"}";}}
}
