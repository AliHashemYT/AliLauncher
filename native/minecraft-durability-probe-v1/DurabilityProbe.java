import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.ClosedChannelException;
import java.nio.channels.FileChannel;
import java.nio.channels.FileLock;
import java.nio.channels.NonWritableChannelException;
import java.nio.channels.OverlappingFileLockException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Arrays;

/** Real file operations; success proves API behavior, not power-loss persistence. */
public final class DurabilityProbe {
    private static int checks;
    private static boolean invoked;
    private static void require(boolean condition, String name) {
        if (!condition) throw new AssertionError(name);
        ++checks;
    }
    private static void writeAll(FileChannel channel, byte[] bytes) throws IOException {
        ByteBuffer data=ByteBuffer.wrap(bytes);
        while(data.hasRemaining()) {
            int n=channel.write(data);
            if(n<=0) throw new IOException("File write made no progress");
        }
    }
    public static int checks() { return checks; }
    public static synchronized int run(String directory) throws Exception {
        if(invoked) throw new IllegalStateException("Durability probe already invoked");
        invoked=true;checks=0;
        Path root=Path.of(directory).toRealPath();
        require(Files.isDirectory(root),"isolated parent directory");
        Path file=root.resolve("ps4-durability-"+Long.toUnsignedString(System.nanoTime(),16)+".dat");
        require(!Files.exists(file),"new test file");
        byte[] marker={(byte)0xe2,(byte)0x98,(byte)0x83,4,5,6,7,8,9,10,11,12};
        int mask=0;
        try {
            // Match Minecraft DirectoryLock: write marker, force metadata, tryLock.
            try(FileChannel channel=FileChannel.open(file,StandardOpenOption.CREATE_NEW,StandardOpenOption.READ,StandardOpenOption.WRITE)) {
                channel.force(false);require(channel.position()==0,"empty force preserves position");
                writeAll(channel,marker);require(channel.position()==marker.length,"marker written");
                channel.force(true);require(channel.size()==marker.length,"metadata force preserves length");
                channel.force(false);require(channel.position()==marker.length,"data force preserves position");
                require(Arrays.equals(Files.readAllBytes(file),marker),"force readback");
            }
            require(Arrays.equals(Files.readAllBytes(file),marker),"closed/reopened readback");mask|=1;
            try(FileChannel channel=FileChannel.open(file,StandardOpenOption.READ,StandardOpenOption.WRITE)) {
                channel.position(marker.length);channel.truncate(5);require(channel.size()==5,"truncate length");
                require(channel.position()==5,"truncate clamps position");
                channel.force(true);require(Arrays.equals(Files.readAllBytes(file),Arrays.copyOf(marker,5)),"truncated force readback");
                channel.truncate(20);require(channel.size()==5,"truncate never extends");
                channel.position(5);writeAll(channel,new byte[]{21,22,23});channel.force(false);
                require(channel.size()==8,"append and data force");
            }
            require(Arrays.equals(Files.readAllBytes(file),new byte[]{marker[0],marker[1],marker[2],4,5,21,22,23}),"reopen final bytes");mask|=2;
            try(FileChannel channel=FileChannel.open(file,StandardOpenOption.READ,StandardOpenOption.WRITE)) {
                FileLock lock=channel.tryLock();require(lock!=null&&lock.isValid()&&!lock.isShared(),"exclusive tryLock");
                require(lock.position()==0&&lock.size()==Long.MAX_VALUE,"full-file lock bounds");
                boolean overlap=false;
                try { FileLock unexpected=channel.tryLock(0,1,false);if(unexpected!=null)unexpected.release(); }
                catch(OverlappingFileLockException expected){overlap=true;}
                require(overlap,"overlapping lock rejected");lock.release();require(!lock.isValid(),"released lock invalid");
                lock.release();require(!lock.isValid(),"repeated release harmless");
                FileLock again=channel.tryLock(0,8,false);require(again!=null&&again.isValid(),"released region reacquired");
                FileLock separate=channel.tryLock(16,8,false);require(separate!=null&&separate.isValid(),"nonoverlapping region acquired");
                separate.release();require(!separate.isValid(),"second region released");
                again.release();require(!again.isValid(),"reacquired lock released");
            }
            FileLock closedLock;
            try(FileChannel channel=FileChannel.open(file,StandardOpenOption.READ,StandardOpenOption.WRITE)) {
                closedLock=channel.tryLock();require(closedLock!=null&&closedLock.isValid(),"lock before channel close");
            }
            require(!closedLock.isValid(),"channel close invalidates lock");mask|=4;
            try(FileChannel readOnly=FileChannel.open(file,StandardOpenOption.READ)) {
                boolean rejected=false;try{readOnly.truncate(1);}catch(NonWritableChannelException expected){rejected=true;}
                require(rejected,"read-only truncate rejected");
                rejected=false;try{FileLock unexpected=readOnly.tryLock(0,8,false);if(unexpected!=null)unexpected.release();}catch(NonWritableChannelException expected){rejected=true;}
                require(rejected,"read-only exclusive lock rejected");
                FileLock shared=readOnly.tryLock(0,8,true);require(shared!=null&&shared.isValid()&&shared.isShared(),"read-only shared lock");
                shared.release();require(!shared.isValid(),"shared lock released");
                readOnly.force(true);require(readOnly.isOpen(),"read-only force permitted");
            }
            require(Files.size(file)==8,"rejected mutations preserve length");mask|=8;
            FileChannel closed=FileChannel.open(file,StandardOpenOption.WRITE);closed.close();
            boolean rejected=false;try{closed.force(true);}catch(ClosedChannelException expected){rejected=true;}
            require(rejected,"closed force rejected");
            rejected=false;try{closed.tryLock();}catch(ClosedChannelException expected){rejected=true;}
            require(rejected,"closed lock rejected");
            FileLock exceptional=null;
            try(FileChannel channel=FileChannel.open(file,StandardOpenOption.READ,StandardOpenOption.WRITE)) {
                exceptional=channel.tryLock();require(exceptional!=null&&exceptional.isValid(),"exception scope acquired");
                throw new IOException("injected Java body exception");
            } catch(IOException expected) {
                require("injected Java body exception".equals(expected.getMessage()),"expected body exception");
            }
            require(exceptional!=null&&!exceptional.isValid(),"exception close invalidates lock");
            try(FileChannel channel=FileChannel.open(file,StandardOpenOption.READ,StandardOpenOption.WRITE)) {
                try(FileLock lock=channel.tryLock()){require(lock!=null&&lock.isValid(),"lock reacquired after exception");}
                channel.force(true);require(channel.size()==8,"final force after exception");
            }
            mask|=16;
        } finally { Files.deleteIfExists(file); }
        require(!Files.exists(file),"test file cleanup");
        return mask;
    }
}
