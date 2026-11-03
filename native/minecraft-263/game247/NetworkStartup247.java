/* AliLauncher — created and maintained by AliHashemYT.
 * Genuine public Authlib request; fatal Errors remain fatal and observable.
 */
package org.alilauncher.port263;
import java.net.*;
import com.mojang.authlib.minecraft.client.MinecraftClient;
import com.mojang.authlib.services.MinecraftServicesEnvironment;
import com.mojang.authlib.services.response.discovery.DiscoveryResponse;
public final class NetworkStartup247 {
    private NetworkStartup247(){}
    public static int verify()throws Exception{
        URI uri=URI.create(MinecraftServicesEnvironment.PROD.getEnvironment().discoveryUrl());
        if(!"https".equals(uri.getScheme())||!"discovery.minecraftservices.com".equals(uri.getHost()))throw new SecurityException("Unexpected production discovery endpoint");
        long began=System.nanoTime();System.out.println("ALI247_PUBLIC_DISCOVERY_BEGIN host=discovery.minecraftservices.com");
        try{
            System.out.println("ALI247_PUBLIC_DISCOVERY_DNS_BEGIN");
            InetAddress[] addresses=InetAddress.getAllByName(uri.getHost());
            if(addresses.length==0)throw new UnknownHostException("Production discovery returned no addresses");
            System.out.println("ALI247_PUBLIC_DISCOVERY_DNS_READY addressCount="+addresses.length);
            System.out.println("ALI247_PUBLIC_DISCOVERY_JSSE_BEGIN");
            javax.net.ssl.SSLContext.getDefault();
            System.out.println("ALI247_PUBLIC_DISCOVERY_JSSE_READY trustPolicy=default");
            System.out.println("ALI247_PUBLIC_DISCOVERY_CLIENT_BEGIN");
            MinecraftClient client=MinecraftClient.unauthenticated(Proxy.NO_PROXY);
            System.out.println("ALI247_PUBLIC_DISCOVERY_CLIENT_READY");
            DiscoveryResponse response=client.get(uri.toURL(),DiscoveryResponse.class);
            if(response==null||response.isOffline()||response.discovery()==null){System.out.println("ALI247_PUBLIC_DISCOVERY_DEFER upstreamOfflineMetadata=true ownershipChecked=false");return 1;}
            System.out.println("ALI247_PUBLIC_DISCOVERY_PASS elapsedMs="+(System.nanoTime()-began)/1_000_000L+" ownershipChecked=false tlsValidation=default");return 0;
        }catch(Exception ordinaryFailure){
            StartupFailure247.report(ordinaryFailure,"public-discovery-deferred");
            System.out.println("ALI247_PUBLIC_DISCOVERY_DEFER tlsValidation=default ownershipChecked=false");return 1;
        }catch(Error fatal){
            StartupFailure247.report(fatal,"public-discovery-fatal");throw fatal;
        }
    }
}
