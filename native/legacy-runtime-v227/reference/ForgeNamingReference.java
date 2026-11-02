package org.ps4java.legacy.reference;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import org.ps4java.legacy.LegacyLoader;

/** Host-only regression using real LaunchWrapper, Mojang Netty and the Orbis module map. */
public final class ForgeNamingReference {
 public static void main(String[] args)throws Exception {
  List<URL> urls=new ArrayList<>();for(int i=1;i<args.length;i++)urls.add(Path.of(args[i]).toUri().toURL());
  Class<?> api=Class.forName("javax.naming.spi.InitialContextFactoryBuilder",true,ClassLoader.getPlatformClassLoader());
  if(api.getClassLoader()!=ClassLoader.getPlatformClassLoader())throw new AssertionError("Fixture did not match Orbis platform JNDI");
  try(LegacyLoader legacy=new LegacyLoader(urls.toArray(new URL[0]),ForgeNamingReference.class.getClassLoader())){
   Class<?> wrapper=Class.forName("net.minecraft.launchwrapper.LaunchClassLoader",true,legacy);
   ClassLoader game=(ClassLoader)wrapper.getConstructor(URL[].class).newInstance((Object)urls.toArray(new URL[0]));
   Object tweaker=Class.forName("org.ps4java.legacyforge.NativeTweaker",true,legacy).getConstructor().newInstance();
   tweaker.getClass().getMethod("injectIntoClassLoader",wrapper).invoke(tweaker,game);
   Thread.currentThread().setContextClassLoader(game);
   if(args[0].equals("old")){
    try{Class.forName("io.netty.bootstrap.Bootstrap",true,game);throw new AssertionError("Old failure not reproduced");}
    catch(NoClassDefFoundError expected){Throwable c=expected;boolean match=false;while(c!=null){if(String.valueOf(c.getMessage()).contains("naming/spi/InitialContextFactoryBuilder")||String.valueOf(c.getMessage()).contains("naming.spi.InitialContextFactoryBuilder"))match=true;c=c.getCause();}if(!match)throw expected;System.out.println("FORGE_NAMING_OLD_FAILURE_REPRODUCED InitialContextFactoryBuilder");}
   }else{
    if(Class.forName(api.getName(),true,game)!=api)throw new AssertionError("Duplicate JNDI class");
    Class<?> bootstrap=Class.forName("io.netty.bootstrap.Bootstrap",true,game);bootstrap.getConstructor().newInstance();
    Class<?> patchy=Class.forName("com.mojang.patchy.BlockingICFB",true,game);
    if(!api.isAssignableFrom(patchy))throw new AssertionError("Mojang blocker lost its JNDI interface");
    if(!javax.naming.spi.NamingManager.hasInitialContextFactoryBuilder())throw new AssertionError("Mojang blocker did not install");
    // Both platform API families remain shared; vecmath remains instance-local.
    for(String n:new String[]{"javax.naming.directory.DirContext","javax.naming.ldap.LdapContext","javax.naming.spi.NamingManager","com.sun.jndi.dns.DnsContextFactory"})
     if(Class.forName(n,false,game)!=Class.forName(n,false,ClassLoader.getPlatformClassLoader()))throw new AssertionError(n);
    if(Class.forName("javax.vecmath.Vector3f",true,game).getClassLoader()==ClassLoader.getPlatformClassLoader())throw new AssertionError("vecmath isolation lost");
    System.out.println("FORGE_NAMING_PASS real_Mojang_Netty_initialized=true blocker_installed=true JNDI_identity_preserved=true vecmath_isolated=true");
   }
  }
 }
}
