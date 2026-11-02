package org.ps4java.auth;
import java.nio.file.*;
import java.io.*;
public final class SessionPolicyReference {
 public static void main(String[]args)throws Exception{
  Path root=Path.of(args[0]);Files.createDirectories(root);
  if(SessionPolicy.remember(root)||SessionPolicy.choice(false,true,false)!=0||SessionPolicy.choice(false,false,false)!=0)throw new AssertionError("Fresh login must use QR without a session-choice dialog");
  Files.writeString(root.resolve("account-storage.ini"),"mode=password-vault\n");
  if(!SessionPolicy.remember(root)||SessionPolicy.choice(true,true,true)!=0||SessionPolicy.choice(false,true,true)!=1)throw new AssertionError("Explicit vault option");
  Files.writeString(root.resolve("account-storage.ini"),"mode=memory\n");if(SessionPolicy.remember(root))throw new AssertionError("Memory choice");
  Files.writeString(root.resolve("account-storage.ini"),"key=not-allowed\n");try{SessionPolicy.remember(root);throw new AssertionError("Invalid preference accepted");}catch(IOException expected){}
  System.out.println("SESSION_POLICY_REFERENCE_PASS firstLaunchQR=true choiceDialogs=false explicitEncryptedVault=true automaticColdUnlockClaimed=false physicalPS4=false");
 }
}
