package org.ps4java.auth;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

/** Nonsecret preference only. No automatic decryption key is saved on disk. */
final class SessionPolicy {
 static boolean remember(Path root)throws IOException {
  Path file=root.resolve("account-storage.ini");
  if(!Files.exists(file,LinkOption.NOFOLLOW_LINKS))return false;
  if(!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(file)||Files.size(file)>128)throw new IOException("Unsafe account storage preference");
  String value=Files.readString(file,StandardCharsets.UTF_8);
  if(value.equals("mode=memory\n"))return false;
  if(value.equals("mode=password-vault\n"))return true;
  throw new IOException("Invalid account storage preference");
 }
 static int choice(boolean existing,boolean crypto,boolean remember){
  if(existing)return crypto?0:1;
  return remember?1:0;
 }
}
