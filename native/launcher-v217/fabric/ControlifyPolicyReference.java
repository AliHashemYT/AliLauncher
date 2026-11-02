package org.ps4java.fabric;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.ps4java.services.Json;
/** Filesystem transaction tests; deliberately does not claim physical gamepad input. */
public final class ControlifyPolicyReference {
 static void check(boolean b){if(!b)throw new AssertionError();}
 static Path game(Path root,String name)throws Exception{Path g=root.resolve(name);Files.createDirectories(g.resolve("config"));Files.createDirectories(g.resolve("saves"));Files.writeString(g.resolve("saves/keep"),"world sentinel");return g;}
 static void write(Path g,String text)throws Exception{Files.writeString(g.resolve("config/controlify.json"),text);}
 static String read(Path g)throws Exception{return Files.readString(g.resolve("config/controlify.json"));}
 static void bad(Path g)throws Exception{try{ControlifyProfilePolicy.apply(g);throw new AssertionError("Expected rejection");}catch(java.io.IOException expected){}}
 public static void main(String[] args)throws Exception{
  Path root=Path.of(args[0]);Files.createDirectories(root);
  Path g=game(root,"existing");String input="{\"global\":{\"delegate_setup\":true,\"vibration_onboarded\":false,\"ui_sounds\":true},\"controllers\":{\"test\":{\"bindings\":[1,2,3]}},\"custom\":17}";
  write(g,input);check(ControlifyProfilePolicy.apply(g).equals("applied"));
  check(Files.readString(g.resolve("config/"+ControlifyProfilePolicy.BACKUP)).equals(input));
  Map<String,Object> data=Json.object(Json.parse(read(g))),global=Json.object(data.get("global"));
  check(global.get("delegate_setup").equals(false)&&global.get("vibration_onboarded").equals(true)&&global.get("load_vibration_natives").equals(false)&&global.get("ui_sounds").equals(true));
  check(Json.encode(data.get("controllers")).equals("{\"test\":{\"bindings\":[1,2,3]}}")&&data.get("custom").equals(17L));
  String applied=read(g);check(ControlifyProfilePolicy.apply(g).equals("already-applied"));check(applied.equals(read(g)));
  // Simulate interruption after the durable journal and before atomic config replacement.
  write(g,input);check(ControlifyProfilePolicy.apply(g).equals("recovered-interrupted-migration"));check(read(g).equals(applied));
  write(g,"{\"global\":{\"delegate_setup\":true},\"user_changed\":true}");String user=read(g);check(ControlifyProfilePolicy.apply(g).equals("subsequent-user-settings-preserved"));check(user.equals(read(g)));
  Path fresh=game(root,"fresh");check(ControlifyProfilePolicy.apply(fresh).equals("applied"));check(Files.size(fresh.resolve("config/"+ControlifyProfilePolicy.BACKUP))==0);
  Path invalid=game(root,"invalid");write(invalid,"{bad");bad(invalid);check(read(invalid).equals("{bad")&&!Files.exists(invalid.resolve("config/"+ControlifyProfilePolicy.BACKUP)));
  Path duplicate=game(root,"duplicate");write(duplicate,"{\"global\":{},\"global\":{}}");bad(duplicate);
  Path conflict=game(root,"conflict");write(conflict,input);Files.writeString(conflict.resolve("config/"+ControlifyProfilePolicy.BACKUP),"different");bad(conflict);check(read(conflict).equals(input));
  Path large=game(root,"large");write(large," ".repeat(ControlifyProfilePolicy.LIMIT+1));bad(large);
  int links=0;
  Path linked=game(root,"linked"),outside=root.resolve("outside.json");Files.writeString(outside,input);
  try{Files.createSymbolicLink(linked.resolve("config/controlify.json"),outside.toAbsolutePath());bad(linked);check(Files.readString(outside).equals(input));links++;}catch(FileSystemException unsupported){System.out.println("SYMLINK_TEST_UNAVAILABLE "+unsupported.getClass().getSimpleName());}
  check(Files.readString(g.resolve("saves/keep")).equals("world sentinel"));
  System.out.println("CONTROLIFY_POLICY_PASS backup=true bindingsPreserved=true idempotent=true userChangesPreserved=true interruptedRecovery=true malformedRejected=true conflictingBackupRejected=true bounded=true symlinkChecksExecuted="+links+" savesPreserved=true physicalPs4=false");
 }
}
