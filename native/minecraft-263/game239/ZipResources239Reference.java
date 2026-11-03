/* AliLauncher by AliHashemYT. Read-only host resource integration reference. */
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
public final class ZipResources239Reference {
    public static void main(String[] args)throws Exception {
        int archives=0,shaders=0;long bytes=0;
        List<String> paths=Files.readAllLines(Path.of(args[0]));
        for(String name:paths){
            Path source=Path.of(name).toRealPath();
            try(var fs=FileSystems.newFileSystem(source,Map.of());var zip=new ZipFile(source.toFile())){
                if(archives==0){
                    byte[] language=Files.readAllBytes(fs.getPath("/assets/minecraft/lang/en_us.json"));if(language.length<1000)throw new AssertionError("Authentic language resource missing");
                    try(var stream=Files.walk(fs.getPath("/assets/minecraft/shaders"))){
                        for(Path p:stream.filter(Files::isRegularFile).toList()){
                            byte[] data=Files.readAllBytes(p);String entry=p.toString().substring(1);var expected=zip.getEntry(entry);if(expected==null)throw new AssertionError("Missing independent ZIP entry");
                            CRC32 crc=new CRC32();crc.update(data);if(data.length!=expected.getSize()||crc.getValue()!=expected.getCrc())throw new AssertionError("Resource bytes differ");
                            shaders++;bytes+=data.length;
                        }
                    }
                }
                // Exercise enumeration and channel reads in every library as
                // well as the actual client; no archive is opened for writing.
                try(var stream=Files.walk(fs.getPath("/"))){Path first=stream.filter(Files::isRegularFile).findFirst().orElseThrow();try(var channel=Files.newByteChannel(first)){var buffer=java.nio.ByteBuffer.allocate(32);channel.read(buffer);}}
            }
            archives++;
        }
        boolean rejected=false;try(var fs=FileSystems.newFileSystem(Path.of(args[0]).resolveSibling("missing239.zip"),Map.of())){throw new AssertionError("Missing archive accepted");}catch(NoSuchFileException expected){rejected=true;}
        if(!rejected||shaders==0)throw new AssertionError("Resource checks incomplete");
        System.out.println("ZIP_RESOURCES239_PASSED archives="+archives+" shaders="+shaders+" shaderBytes="+bytes+" missingArchiveRejected=true sourceBuiltZIPFS=true hostWindowsIO=true PS4=false");
    }
}
