package org.ps4java.auth;
import org.ps4java.legacy.LegacyLogging;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import org.apache.logging.log4j.*;
/** Actual old Log4j configuration and existing token guard; synthetic text only. */
public final class LoggingReference {
 public static void main(String[]args)throws Exception{
  Path game=Path.of(args[1]);Files.createDirectories(game.resolve("config"));
  Path p=LegacyLogging.configure(Path.of(args[0]),game);String xml=Files.readString(p);
  if(xml.contains("RollingRandomAccessFile")||xml.contains("ref=\"File\"")||!xml.contains("<RegexFilter regex=")||!xml.contains("NETWORK_PACKETS"))throw new AssertionError("Logging filters/routing");
  if(!LegacyLogging.configure(Path.of(args[0]),game).equals(p))throw new AssertionError("Idempotence");
  String secret="synthetic.repair.token.217";ByteArrayOutputStream bytes=new ByteArrayOutputStream();PrintStream console=System.out;
  try(PrintStream guard=new PrintStream(new AuthLogGuard(bytes,secret.toCharArray()),true,"UTF-8")){
   System.setOut(guard);Logger logger=LogManager.getLogger("LegacyLoggingReference");logger.info("GUARDED_NORMAL_MESSAGE "+secret);logger.info("FILTERED_MARKER ${synthetic.invalid}");guard.flush();
  }finally{System.setOut(console);}
  String output=bytes.toString("UTF-8");if(!output.contains("GUARDED_NORMAL_MESSAGE")||!output.contains("<redacted-account-token>")||output.contains(secret)||output.contains("FILTERED_MARKER"))throw new AssertionError("Actual logger bypassed token guard or filter");
  if(Files.exists(game.resolve("logs/latest.log")))throw new AssertionError("Unprotected relative file appender");
  Files.writeString(p,"user sentinel",StandardCharsets.UTF_8);try{LegacyLogging.configure(Path.of(args[0]),game);throw new AssertionError("Unexpected existing file overwritten");}catch(IOException expected){}
  if(!Files.readString(p).equals("user sentinel"))throw new AssertionError("Sentinel changed");
  System.out.println("LEGACY_LOGGING_REFERENCE_PASS actualUpstreamLog4j=true guardedConsole=true originalFiltersRetained=true unsafeRelativeAppenderRemoved=true existingFilePreserved=true");
 }
}
