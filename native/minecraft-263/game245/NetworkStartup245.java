/* AliLauncher — created and maintained by AliHashemYT.
 * Genuine unauthenticated public service-discovery request. No user/profile,
 * entitlement or access-token state is manufactured or replaced.
 */
package org.alilauncher.port263;
import java.net.Proxy;
import java.net.URI;
import com.mojang.authlib.minecraft.client.MinecraftClient;
import com.mojang.authlib.services.MinecraftServicesEnvironment;
import com.mojang.authlib.services.response.discovery.DiscoveryResponse;
public final class NetworkStartup245 {
    private NetworkStartup245(){}
    public static int verify()throws Exception{
        URI uri=URI.create(MinecraftServicesEnvironment.PROD.getEnvironment().discoveryUrl());
        if(!"https".equals(uri.getScheme())||!"discovery.minecraftservices.com".equals(uri.getHost()))throw new SecurityException("Unexpected production discovery endpoint");
        long began=System.nanoTime();System.out.println("ALI245_PUBLIC_DISCOVERY_BEGIN host=discovery.minecraftservices.com");
        // Exercise the exact API used by the game's discovery task directly,
        // where a missing native Error reaches the existing checked JNI caller.
        // Authlib retains its normal HTTP timeouts and JSSE trust validation.
        try{
            DiscoveryResponse response=MinecraftClient.unauthenticated(Proxy.NO_PROXY).get(uri.toURL(),DiscoveryResponse.class);
            if(response==null||response.isOffline()||response.discovery()==null){System.out.println("ALI245_PUBLIC_DISCOVERY_DEFER upstreamOfflineMetadata=true ownershipChecked=false");return 1;}
            System.out.println("ALI245_PUBLIC_DISCOVERY_PASS elapsedMs="+(System.nanoTime()-began)/1_000_000L+" ownershipChecked=false tlsValidation=default");return 0;
        }catch(Exception normalNetworkFailure){
            // Preserve Authlib's ordinary failure/offline behavior. No value or
            // readiness future is replaced; Main still performs the real fetch.
            System.out.println("ALI245_PUBLIC_DISCOVERY_DEFER type="+normalNetworkFailure.getClass().getName()+" tlsValidation=default ownershipChecked=false");return 1;
        }
    }
}
