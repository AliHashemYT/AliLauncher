/* AliLauncher — created and maintained by AliHashemYT. Actual official entry. */
package org.alilauncher.port263;
import java.nio.file.*;
import java.util.*;
import org.ps4java.auth.LauncherAccount;

public final class Game263 {
    private static native int prepareGraphics();
    private static native void phase(int phase);
    private Game263(){}
    public static void run(String directory)throws Throwable {
        phase(401);
        Path game=Path.of(directory).toAbsolutePath().normalize();
        if(!game.toString().matches("/data/ps4java/launcher/v1/instances/i-[a-z0-9-]{1,45}/game"))throw new IllegalArgumentException("Experimental game directory rejected");
        if(Runtime.version().feature()!=25)throw new IllegalStateException("Actual Java25 required");
        if(!System.getProperty("os.name").equals("Orbis"))throw new IllegalStateException("This boot path requires native Orbis");
        System.out.println("JAVA25_GAME_RUNTIME feature=25 maxHeapBytes="+Runtime.getRuntime().maxMemory()+" backend=native-vulkan mode=authenticated");
        phase(402);
        LauncherAccount.invokeOwned(new String[]{"--version","26.3","--versionType","release","--gameDir",game.toString(),"--assetsDir","/data/ps4java/port263/content/assets","--assetIndex","34","--width","1280","--height","720","--graphicsBackend","vulkan"},arguments->{
            phase(403);int result=prepareGraphics();if(result!=0)throw new IllegalStateException("Native Orbis graphics preparation failed: "+result);
            phase(404);
            // Reflect only to keep this original bootstrap free of bundled game
            // classes. Do not replace, simulate or swallow the upstream main.
            Class<?> main=Class.forName("net.minecraft.client.main.Main");
            phase(405);
            try{main.getMethod("main",String[].class).invoke(null,(Object)arguments);}
            catch(java.lang.reflect.InvocationTargetException failure){throw failure.getCause();}
            phase(406);
        });
        phase(407);
    }
}
