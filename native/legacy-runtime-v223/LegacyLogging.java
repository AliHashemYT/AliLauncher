package org.ps4java.legacy;
import java.io.IOException;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
/** Retain Mojang's logging filters; route through the existing guarded per-run/per-instance sinks. */
public final class LegacyLogging {
 private LegacyLogging(){}
 public static Path configure(Path official,Path game)throws IOException{
  String xml=Files.readString(official,StandardCharsets.UTF_8);
  String start="        <RollingRandomAccessFile ",end="        </RollingRandomAccessFile>";
  int first=xml.indexOf(start),last=xml.indexOf(end);
  if(first<0||last<first||first!=xml.lastIndexOf(start)||!xml.contains("<RegexFilter regex="))throw new IOException("Unreviewed legacy logging template");
  String output=xml.substring(0,first)+xml.substring(last+end.length());
  String fileRef="            <AppenderRef ref=\"File\"/>";
  if(output.indexOf(fileRef)<0||output.indexOf(fileRef)!=output.lastIndexOf(fileRef))throw new IOException("Unreviewed legacy logging appender");
  output=output.replace(fileRef,"");
  Path target=game.resolve("config/orbiscraft-legacy-log4j2-2.23.xml");
  if(Files.exists(target,LinkOption.NOFOLLOW_LINKS)){
   if(Files.isSymbolicLink(target)||!Files.isRegularFile(target,LinkOption.NOFOLLOW_LINKS)||!Files.readString(target).equals(output))throw new IOException("Unexpected generated legacy logging file; existing file kept");
  }else Files.writeString(target,output,StandardCharsets.UTF_8,StandardOpenOption.CREATE_NEW);
  System.setProperty("log4j.configurationFile",target.toUri().toString());return target;
 }
}
