import java.io.*;
import java.nio.*;
import java.nio.channels.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
/** Bounded real-file operations used by region files and atomic NBT saves. */
public final class WorldStorageProbe {
 private static int checks;
 private static void require(boolean ok,String text){if(!ok)throw new AssertionError(text);++checks;}
 public static int run(String root)throws Exception {
  checks=0;Path directory=Path.of(root).toRealPath();Path file=Files.createTempFile(directory,"ps4-world-io-",".tmp"),moved=file.resolveSibling(file.getFileName()+".moved");
  try {
   byte[] source=new byte[12288];for(int i=0;i<source.length;++i)source[i]=(byte)(i*31+7);
   try(FileChannel channel=FileChannel.open(file,StandardOpenOption.READ,StandardOpenOption.WRITE)){
    require(channel.position()==0,"initial position");ByteBuffer data=ByteBuffer.allocateDirect(source.length);data.put(source).flip();long position=8192;
    while(data.hasRemaining()){int n=channel.write(data,position);if(n<=0)throw new IOException("positioned write made no progress");position+=n;}
    require(channel.position()==0,"pwrite preserves position");require(channel.size()==8192+source.length,"64-bit file size");channel.force(true);++checks;
    channel.position(8192);ByteBuffer a=ByteBuffer.allocateDirect(4096),b=ByteBuffer.allocateDirect(8192);ByteBuffer[] vectors={a,b};long total=0;
    while(a.hasRemaining()||b.hasRemaining()){long n=channel.read(vectors);if(n<=0)throw new IOException("scatter read made no progress");total+=n;}
    require(total==source.length,"scatter full length");a.flip();b.flip();byte[] actual=new byte[source.length];a.get(actual,0,4096);b.get(actual,4096,8192);require(Arrays.equals(source,actual),"scatter byte identity");
    require(channel.position()==8192+source.length,"readv advances position");a.clear();require(channel.read(new ByteBuffer[]{a})==-1,"scatter EOF");
    channel.position(3);ByteBuffer check=ByteBuffer.allocate(37);require(channel.read(check,8192+71)==37,"positioned read");require(channel.position()==3,"pread preserves position");check.flip();for(int i=0;i<37;++i)require(check.get()==source[71+i],"positioned bytes");
    ByteBuffer replace=ByteBuffer.wrap(new byte[]{3,4,5,6});require(channel.write(replace,8192+17)==4,"heap-buffer positioned update");channel.truncate(8192+4096);require(channel.size()==12288,"sector-style truncate");channel.force(false);++checks;
   }
   Files.move(file,moved,StandardCopyOption.ATOMIC_MOVE);require(!Files.exists(file)&&Files.isRegularFile(moved),"atomic rename");
   try(FileChannel reopened=FileChannel.open(moved,StandardOpenOption.READ)){ByteBuffer bytes=ByteBuffer.allocate(4);require(reopened.read(bytes,8192+17)==4,"reopen positioned read");require(Arrays.equals(bytes.array(),new byte[]{3,4,5,6}),"reopened bytes");}
   try(OutputStream output=new GZIPOutputStream(Files.newOutputStream(moved,StandardOpenOption.TRUNCATE_EXISTING));DataOutputStream data=new DataOutputStream(output)){data.writeUTF("world-storage-fixture");data.writeInt(3465);data.writeLong(0x123456789L);}
   try(DataInputStream data=new DataInputStream(new GZIPInputStream(Files.newInputStream(moved)))){require(data.readUTF().equals("world-storage-fixture"),"compressed UTF");require(data.readInt()==3465,"compressed int");require(data.readLong()==0x123456789L,"compressed long");require(data.read()==-1,"compressed EOF");}
   return checks;
  }finally{Files.deleteIfExists(file);Files.deleteIfExists(moved);}
 }
 public static void main(String[] args)throws Exception{System.out.println("WORLD_STORAGE_CHECKS "+run(args[0]));}
}
