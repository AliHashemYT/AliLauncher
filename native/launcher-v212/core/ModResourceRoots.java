package org.ps4java.launch;
import java.io.IOException;
import java.net.URI;
import java.nio.file.*;
import java.util.Map;
/** Orbis resource adapter used by the genuine upstream ModContainerImpl. */
public final class ModResourceRoots {
 private ModResourceRoots(){}
 public static Path root(Path source)throws IOException{
  Path path=source.toRealPath();if(Files.isDirectory(path))return path;
  URI uri=URI.create("jar:"+path.toUri());FileSystem fs;
  try{fs=FileSystems.getFileSystem(uri);}
  catch(FileSystemNotFoundException missing){
   try{fs=FileSystems.newFileSystem(uri,Map.of("orbis.readOnlyPool",Boolean.TRUE));}
   catch(FileSystemAlreadyExistsException race){fs=FileSystems.getFileSystem(uri);}
  }
  if(!fs.isReadOnly())throw new IOException("Mod resource filesystem did not activate read-only policy");
  return fs.getPath("/");
 }
}
