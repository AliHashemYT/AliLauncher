package org.ps4java.auth;
import java.nio.file.*;
import java.io.*;
public final class SessionPolicyReference {
 public static void main(String[]args)throws Exception{
  Path root=Path.of(args[0]);Files.createDirectories(root);
  if(!SessionPolicy.remember(root)||SessionPolicy.passwordVault(root)||new NativeAccountUi(root).sessionChoice(false,true)!=0||new NativeAccountUi(root).sessionChoice(true,true)!=1)throw new AssertionError("Fresh platform policy must use QR without a password-vault choice");
  Files.writeString(root.resolve("account-storage.ini"),"mode=platform\n");
  if(!SessionPolicy.remember(root)||SessionPolicy.passwordVault(root)||new NativeAccountUi(root).sessionChoice(false,true)!=0||new NativeAccountUi(root).sessionChoice(true,true)!=1)throw new AssertionError("Native Settings platform preference rejected or creates a password vault");
  Files.writeString(root.resolve("account-storage.ini"),"mode=password-vault\n");
  if(!SessionPolicy.remember(root)||SessionPolicy.choice(true,true,true)!=0||SessionPolicy.choice(false,true,true)!=1)throw new AssertionError("Explicit vault option");
  if(!SessionPolicy.passwordVault(root)||new NativeAccountUi(root).sessionChoice(true,true)!=0||new NativeAccountUi(root).sessionChoice(false,true)!=1)throw new AssertionError("Explicit legacy vault policy lost");
  Files.writeString(root.resolve("account-storage.ini"),"mode=memory\n");if(SessionPolicy.remember(root))throw new AssertionError("Memory choice");
  Files.writeString(root.resolve("account-storage.ini"),"key=not-allowed\n");try{SessionPolicy.remember(root);throw new AssertionError("Invalid preference accepted");}catch(IOException expected){}
  try{new NativeAccountUi(root);throw new AssertionError("Invalid UI preference accepted");}catch(IOException expected){}
  System.out.println("SESSION_POLICY_REFERENCE_PASS firstLaunchQR=true nativePlatformPreference=true platformFailureDoesNotPromptForVault=true explicitEncryptedVault=true automaticColdUnlockClaimed=false physicalPS4=false");
 }
}
