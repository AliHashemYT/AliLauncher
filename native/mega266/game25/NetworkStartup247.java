/* AliLauncher — created and maintained by AliHashemYT.
 * 2.63 game25 copy of the 2.47 startup discovery check (same class name: game25.bin calls it by name).
 * Genuine public Authlib request; fatal Errors remain fatal and observable.
 *
 * Authlib 13 (26.4) replaced MinecraftClient.unauthenticated(Proxy) with unauthenticated(Proxy,String),
 * so the 2.47 class, linked against authlib 10, stopped 26.4 with NoSuchMethodError before the game
 * started. This copy picks whichever overload the running authlib has. If neither exists the check is
 * deferred, as for any ordinary network failure; it never decides ownership. */
package org.alilauncher.port263;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.net.*;
import com.mojang.authlib.minecraft.client.MinecraftClient;
import com.mojang.authlib.services.MinecraftServicesEnvironment;
import com.mojang.authlib.services.response.discovery.DiscoveryResponse;
public final class NetworkStartup247 {
    private NetworkStartup247(){}

    static MinecraftClient unauthenticated(String version)throws Exception{
        Method chosen=null;Object[] args=null;
        for(Method m:MinecraftClient.class.getMethods()){
            if(!m.getName().equals("unauthenticated")||!Modifier.isStatic(m.getModifiers())||!MinecraftClient.class.isAssignableFrom(m.getReturnType()))continue;
            Class<?>[] p=m.getParameterTypes();
            if(p.length==2&&p[0]==Proxy.class&&p[1]==String.class){chosen=m;args=new Object[]{Proxy.NO_PROXY,version};break;}
            if(p.length==1&&p[0]==Proxy.class&&chosen==null){chosen=m;args=new Object[]{Proxy.NO_PROXY};}
        }
        if(chosen==null)throw new NoSuchMethodException("authlib MinecraftClient.unauthenticated(Proxy[,String])");
        System.out.println("ALI263_PUBLIC_DISCOVERY_CLIENT_FACTORY parameters="+chosen.getParameterCount());
        try{return (MinecraftClient)chosen.invoke(null,args);}
        catch(InvocationTargetException wrapped){Throwable cause=wrapped.getCause();if(cause instanceof Error e)throw e;if(cause instanceof Exception e)throw e;throw wrapped;}
    }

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
            MinecraftClient client=unauthenticated(System.getProperty("alilauncher.game25.version",""));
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
