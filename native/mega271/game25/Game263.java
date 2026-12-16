/* AliLauncher — created and maintained by AliHashemYT.
 * 2.63 game25.bin entry: the generic Java 25 + SDL3 route (26.4 and later SDL3-era releases).
 * Same class name and native methods as the 26.3 entry so the linked JNI bindings in
 * game-graphics.o and game_main stay as they are; it ships in /app0/game25/boot.jar, never
 * in /app0/game263/boot.jar. Version and asset index come from game25.bin, which read them from
 * the install receipt and hash-checked every file the receipt names. */
package org.alilauncher.port263;
import java.nio.file.*;
import org.ps4java.auth.LauncherAccount;

public final class Game263 {
    private static native int prepareGraphics();
    static native void phase(int phase);
    static final String ASSETS="/data/ps4java/port263/content/assets";
    private Game263(){}

    /* The pipeline lock is applied by KnotHooks under Fabric: check here, before Util reads max.bg.threads. */
    static boolean pipelineLockFits(){
        try(var in=Game263.class.getClassLoader().getResourceAsStream(PipelineCompileLock.TARGET.replace('.','/')+".class")){
            return in!=null&&PipelineCompileLock.transform(in.readAllBytes())!=null;
        }catch(Throwable failure){System.out.println("ALI268 pipeline lock check failed: "+failure);return false;}
    }
    public static void run(String directory)throws Throwable {
        phase(401);
        Path game=Path.of(directory).toAbsolutePath().normalize();
        if(!game.toString().matches("/data/ps4java/launcher/v1/instances/i-[a-z0-9-]{1,45}/game"))throw new IllegalArgumentException("Experimental game directory rejected");
        if(Runtime.version().feature()!=25)throw new IllegalStateException("Actual Java25 required");
        if(!System.getProperty("os.name").equals("Orbis"))throw new IllegalStateException("This boot path requires native Orbis");
        // game25.bin read and checked the receipt and hashed every file it names before Java started.
        String version=System.getProperty("alilauncher.game25.version",""),index=System.getProperty("alilauncher.game25.assetIndex",""),assets=ASSETS;
        if(!version.matches("[0-9][A-Za-z0-9._-]{0,31}")||version.contains("..")||!index.matches("[A-Za-z0-9._-]{1,32}")||index.contains(".."))throw new IllegalStateException("game25 launch values rejected");
        if(!Files.isRegularFile(Path.of(assets,"indexes",index+".json"),LinkOption.NOFOLLOW_LINKS))throw new IllegalStateException("game25 asset index missing");
        String type=System.getProperty("alilauncher.game25.versionType","release");if(!type.equals("release")&&!type.equals("snapshot"))type="release";
        System.out.println("JAVA25_GAME_RUNTIME feature=25 maxHeapBytes="+Runtime.getRuntime().maxMemory()+" backend=native-vulkan mode=authenticated route=game25 version="+version+" assetIndex="+index);
        phase(402);
        LauncherAccount.invokeOwned(new String[]{"--version",version,"--versionType",type,"--gameDir",game.toString(),"--assetsDir",assets,"--assetIndex",index,"--width","1280","--height","720","--graphicsBackend","vulkan"},arguments->{
            phase(403);int result=prepareGraphics();if(result!=0)throw new IllegalStateException("Native Orbis graphics preparation failed: "+result);
            phase(404);
            // 2.68: Fabric (Knot) by default; the fixes below are then applied by KnotHooks to the class bytes.
            if(FabricLaunch.wanted(game)){
                GameDistances.apply(game);
                OptionsGuard.apply(game);
                System.setProperty("io.netty.eventLoopThreads","2");
                System.setProperty("java.util.concurrent.ForkJoinPool.common.parallelism","2");
                if(pipelineLockFits()){System.setProperty("max.bg.threads","3");System.out.println("ALI264 workers: max.bg.threads=3");}
                CrashWatchdog.start(game);
                phase(405);
                FabricLaunch.run(game,arguments);
            }else{
                StartProgress.show(StartProgress.GAME,0,0);
                // Shape-checked rewrites, defined before Minecraft loads the classes. Only the JNA one stops the game when
                // it does not fit: Minecraft would end there anyway, with a message nobody understands.
                TransientBufferFix.install();
                JnaBootstrapFix.install();
                // 2.67: fixed-size IO-Worker/Download pools (must run before Util loads; otherwise it installs nothing).
                IoPoolCap.install();
                // 2.64: Minecraft sizes its worker pool (chunk generation and meshing) from max.bg.threads when
                // Util first loads, which is after this point. game25.bin passes 1, the 2.55 limit that kept
                // native pipeline compiles apart; with those compiles under a lock, 3 workers are safe.
                if(PipelineCompileLock.install()){System.setProperty("max.bg.threads","3");System.out.println("ALI264 workers: max.bg.threads=3");}
                else System.out.println("ALI264 workers: max.bg.threads stays "+System.getProperty("max.bg.threads"));
                GameDistances.apply(game);
                OptionsGuard.apply(game);
                // 2.66: fewer threads. A 2.65 run (6 processors, 4 workers) could no longer start native threads after
                // 5 minutes. Netty's event loops and the common ForkJoin pool default to 2x / 1x the processor count.
                System.setProperty("io.netty.eventLoopThreads","2");
                System.setProperty("java.util.concurrent.ForkJoinPool.common.parallelism","2");
                CrashWatchdog.start(game);
                // Reflect only to keep this bootstrap free of bundled game classes.
                Class<?> main=Class.forName("net.minecraft.client.main.Main");
                phase(405);
                try{main.getMethod("main",String[].class).invoke(null,(Object)arguments);}
                catch(java.lang.reflect.InvocationTargetException failure){throw failure.getCause();}
            }
            phase(406);
        });
        phase(407);
    }
}
