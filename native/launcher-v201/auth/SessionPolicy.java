package org.ps4java.auth;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

/** Nonsecret preference only. Platform storage and legacy password vault are distinct. */
final class SessionPolicy {
 private static String mode(Path root)throws IOException {
  Path file=root.resolve("account-storage.ini");
  if(!Files.exists(file,LinkOption.NOFOLLOW_LINKS))return "platform";
  if(!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(file)||Files.size(file)>128)throw new IOException("Unsafe account storage preference");
  String value=Files.readString(file,StandardCharsets.UTF_8);
  if(value.equals("mode=memory\n"))return "memory";
  if(value.equals("mode=platform\n"))return "platform";
  if(value.equals("mode=password-vault\n"))return "password-vault";
  throw new IOException("Invalid account storage preference");
 }
 static boolean remember(Path root)throws IOException{return !mode(root).equals("memory");}
 static boolean passwordVault(Path root)throws IOException{return mode(root).equals("password-vault");}
 static int legacyChoice(boolean existing,boolean crypto,boolean passwordVault){
  // A failed platform store does not authorize prompting for or creating a vault.
  return passwordVault?choice(existing,crypto,true):(existing?1:0);
 }
 static int choice(boolean existing,boolean crypto,boolean remember){
  if(existing)return crypto?0:1;
  return remember?1:0;
 }
}
