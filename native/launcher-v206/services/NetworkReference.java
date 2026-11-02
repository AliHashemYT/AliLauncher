package org.ps4java.services;
import java.nio.file.*;
import java.security.*;
import java.security.cert.*;
import java.io.*;
import java.util.*;
/** No credentials or device-code requests. Only public metadata and unauthenticated GET probes. */
public final class NetworkReference {
 public static void main(String[]args)throws Exception{
  TrustedHttps.configure();KeyStore ks=KeyStore.getInstance("JKS");try(var in=Files.newInputStream(Path.of(System.getProperty("ps4java.trustStore")))){ks.load(in,"changeit".toCharArray());}
  int checked=0;for(var names=ks.aliases();names.hasMoreElements();){String alias=names.nextElement();if(ks.isKeyEntry(alias))throw new AssertionError("Private key in public trust bundle");X509Certificate c=(X509Certificate)ks.getCertificate(alias);if(c.getBasicConstraints()<0)throw new AssertionError("Non-CA trust anchor");checked++;}
  if(checked!=118)throw new AssertionError("Trust root count");
  List<Object> results=new ArrayList<>();
  String[]urls={"https://login.microsoftonline.com/consumers/v2.0/.well-known/openid-configuration","https://user.auth.xboxlive.com/user/authenticate","https://xsts.auth.xboxlive.com/xsts/authorize","https://api.minecraftservices.com/minecraft/profile","https://piston-meta.mojang.com/mc/game/version_manifest_v2.json","https://libraries.minecraft.net/com/mojang/brigadier/1.1.8/brigadier-1.1.8.jar","https://meta.fabricmc.net/v2/versions/loader/1.20.1","https://maven.fabricmc.net/net/fabricmc/fabric-loader/0.16.14/fabric-loader-0.16.14.pom","https://api.modrinth.com/v2/project/controlify"};
  for(String url:urls){java.net.URI u=java.net.URI.create(url);javax.net.ssl.HttpsURLConnection c=(javax.net.ssl.HttpsURLConnection)u.toURL().openConnection();c.setInstanceFollowRedirects(false);c.setConnectTimeout(15000);c.setReadTimeout(15000);c.setRequestProperty("User-Agent","OrbisCraft-private-development/1.87");long begin=System.nanoTime();
   try{c.connect();String cipher=c.getCipherSuite();int status=c.getResponseCode();if(!cipher.startsWith("TLS_"))throw new AssertionError("No negotiated TLS");results.add(Json.map("host",u.getHost(),"httpStatus",status,"tlsCipher",cipher,"elapsedMs",(System.nanoTime()-begin)/1000000L,"certificateAndHostnameValidation",true,"authenticationAttempted",false));}
   finally{c.disconnect();}
  }
  Files.writeString(Path.of(args[0]),Json.encode(Json.map("status","PC_pass","roots",checked,"hostTrustStoreCopied",false,"requests",results,"physicalPS4",false)));System.out.println("HTTPS_REFERENCE_PASS hosts="+results.size()+" roots="+checked+" authenticated=false physicalPS4=false");
 }
}
