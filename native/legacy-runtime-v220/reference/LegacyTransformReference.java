package org.ps4java.legacy.reference;
import java.nio.file.*;
import java.util.zip.*;
import org.ps4java.legacy.LegacyClassMapping;

/** Host-only differential comparison of the actual transformed game classes; no game is started. */
public final class LegacyTransformReference {
 public static void main(String[] args)throws Exception {
  Path out=Path.of(args[1]);Files.createDirectories(out);System.setProperty("ps4java.legacy.optifine",args[2]);
  try(ZipFile z=new ZipFile(args[0])){for(String name:new String[]{"ave","ave$16","bpo","bho","bhp"}){byte[] b;try(var in=z.getInputStream(z.getEntry(name+".class"))){b=in.readAllBytes();}Files.write(out.resolve(name+".class"),LegacyClassMapping.transform(b));}}
  System.out.println("LEGACY_TRANSFORM_REFERENCE_DUMPED exactOriginalInputs=true optifine="+args[2]);
 }
}
