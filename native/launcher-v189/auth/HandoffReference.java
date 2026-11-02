package org.ps4java.auth;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.ps4java.services.Json;
/** Synthetic, memory-only capability fixtures. Does not exercise Sce LoadExec or authenticate. */
public final class HandoffReference {
 public static void main(String[]args)throws Exception{
  LaunchIdentity original=LaunchIdentity.verified("FixturePlayer","1234567890abcdef1234567890abcdef","SYNTHETIC_ACCESS_ONLY",System.nanoTime()+60000000000L,AccountSession.SYSTEM);
  byte[] encoded=original.envelope();LaunchIdentity copy=LauncherAccount.decode(encoded);
  String[] launch=copy.arguments(new String[]{"--version","1.20.1","--demo","--disableMultiplayer","--disableChat"});List<String> values=Arrays.asList(launch);
  if(values.contains("--demo")||values.contains("--disableMultiplayer")||values.contains("--disableChat")||!copy.ownershipVerified())throw new AssertionError("Licensed handoff arguments");
  if(copy.toString().contains("SYNTHETIC_ACCESS_ONLY"))throw new AssertionError("Diagnostic token leak");
  int rejected=0;for(Map<String,Object>bad:List.of(Json.map("schema",1,"javaOwnership",false),Json.map("schema",1,"javaOwnership",true,"name","FixturePlayer","uuid","bad","access","synthetic","expiresEpochMs",System.currentTimeMillis()+60000),Json.map("schema",1,"javaOwnership",true,"name","FixturePlayer","uuid","1234567890abcdef1234567890abcdef","access","synthetic","expiresEpochMs",System.currentTimeMillis()-1))){
   try{LauncherAccount.decode(Json.encode(bad).getBytes(StandardCharsets.UTF_8));throw new AssertionError("Invalid capability accepted");}catch(IOException expected){rejected++;}
  }
  Arrays.fill(encoded,(byte)0);Arrays.fill(launch,null);copy.close();original.close();
  if(rejected!=3||LauncherAccount.ready())throw new AssertionError("Unexpected account state");
  System.out.println("HANDOFF_JAVA_REFERENCE_PASS owned_arguments=true invalid_or_expired_rejected=true secret_diagnostics_redacted=true native_descriptor_inheritance_tested=false physicalPS4=false");
 }
}
