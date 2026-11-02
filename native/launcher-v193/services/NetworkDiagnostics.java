package org.ps4java.services;
import java.net.*;
import java.util.*;
import javax.net.ssl.*;
/** Public GET probes only. HTTP 4xx on an auth endpoint proves neither login nor ownership. */
final class NetworkDiagnostics {
 static Object run(LauncherServicesWorker worker)throws Exception{
  TrustedHttps.configure();List<Object>rows=new ArrayList<>();int tlsPassed=0;
  String[]urls={"https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode","https://login.microsoftonline.com/consumers/oauth2/v2.0/token","https://user.auth.xboxlive.com/user/authenticate","https://xsts.auth.xboxlive.com/xsts/authorize","https://api.minecraftservices.com/minecraft/profile","https://piston-meta.mojang.com/mc/game/version_manifest_v2.json","https://libraries.minecraft.net/com/mojang/brigadier/1.1.8/brigadier-1.1.8.jar","https://resources.download.minecraft.net/","https://meta.fabricmc.net/v2/versions/loader/1.20.1","https://maven.fabricmc.net/net/fabricmc/fabric-loader/0.16.14/fabric-loader-0.16.14.pom","https://api.modrinth.com/v2/project/controlify","https://cdn.modrinth.com/"};
  for(String url:urls){worker.control();URI uri=URI.create(url);HttpsURLConnection c=null;long begin=System.nanoTime();
   try{c=(HttpsURLConnection)uri.toURL().openConnection();c.setConnectTimeout(8000);c.setReadTimeout(8000);c.setInstanceFollowRedirects(false);c.setRequestProperty("User-Agent",LauncherServicesWorker.AGENT);c.connect();String cipher=c.getCipherSuite();int status=c.getResponseCode();tlsPassed++;
    rows.add(Json.map("id",uri.getHost()+uri.getPath(),"title",uri.getHost(),"description","GET HTTP "+status+"; "+cipher,"ps4Compatibility","TLS validated; authentication NOT tested","httpStatus",status,"elapsedMs",(System.nanoTime()-begin)/1000000L,"tlsValidated",true,"serverDate",String.valueOf(c.getHeaderField("Date"))));
   }catch(Exception failure){rows.add(Json.map("id",uri.getHost(),"title",uri.getHost(),"description",TrustedHttps.reason(failure),"ps4Compatibility","Failed","httpStatus",0,"tlsValidated",false,"elapsedMs",(System.nanoTime()-begin)/1000000L));}
   finally{if(c!=null)c.disconnect();}
   worker.progress("network-checks",rows.size(),urls.length,"Public TLS checks; no sign-in or token request");
  }
  return Json.map("networkChecks",rows,"versions",rows,"message",tlsPassed+" / "+urls.length+" HTTPS connections validated; GET auth errors are expected. No login attempted.","tlsPassed",tlsPassed,"localEpochMs",System.currentTimeMillis(),"authenticationAttempted",false,"dnsSettingsChanged",false);
 }
}
