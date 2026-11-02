package org.ps4java.launch;

import java.io.*;
import java.lang.reflect.*;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.lang.management.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Original signed game in its own loader; normal demo restrictions remain. */
public final class RealMinecraftStart {
    private static native void checkpoint(int value);
    private static native int terminationSignal();
    private static boolean nativeEvents;
    private static final AtomicBoolean ended = new AtomicBoolean();
    private static volatile boolean titleObserved;
    private static volatile boolean renderLoopObserved;
    private static volatile boolean stopRequested;
    private static boolean diagnostic;
    private static long startedNanos;

    private static synchronized void event(String name, int phase) {
        System.out.println("REAL_MINECRAFT " + name);
        System.out.flush();
        if (nativeEvents && phase > 0) checkpoint(phase);
    }
    private static boolean inActualRenderLoop() {
        return WorldPerformanceObserver.inActualRenderLoop();
    }
    private static void observe(ClassLoader loader, int seconds) {
        try {
            int stable = 0; boolean worldBefore = false, deadlineReported = false, firstTitle = false;
            String previous = "";
            long deadline = System.nanoTime() + seconds * 1_000_000_000L;
            long nextMetric = 0;
            WorldPerformanceObserver performance=new WorldPerformanceObserver(startedNanos,System.getProperty("ps4java.launch.mode","interactive"),Integer.getInteger("ps4java.world.diagnostic.seconds",180),System.out);
            Field screen = null, overlay = null, level = null, player = null;
            Method instance = null, stop = null, running = null, fps = null, frameTime = null;
            while (!ended.get()) {
                Thread.sleep(2000);
                if (!renderLoopObserved && !inActualRenderLoop()) {
                    if (!deadlineReported && System.nanoTime() >= deadline) {
                        event("startup_observer_deadline_waiting_for_native_recovery", 0);
                        deadlineReported = true; // Continue observing progressing startup; native recovery owns timeout.
                    }
                    continue;
                }
                if (!renderLoopObserved) {
                    renderLoopObserved = true;
                    event("actual_render_loop_observed", 3);
                    Class<?> minecraft = Class.forName(FabricNames.className("enn"), false, loader);
                    instance = FabricNames.getMethod(minecraft,"N"); stop = FabricNames.getMethod(minecraft,"p");
                    running = FabricNames.getMethod(minecraft,"q");fps=FabricNames.getMethod(minecraft,"m");frameTime=FabricNames.getMethod(minecraft,"n");
                    screen = FabricNames.getField(minecraft,"z");level=FabricNames.getField(minecraft,"s");player=FabricNames.getField(minecraft,"t");
                    overlay = FabricNames.getDeclaredField(minecraft,"aW"); overlay.setAccessible(true);
                    event("responsive_render_loop_startup_watchdog_disarmed", 0);
                }
                Object client = instance.invoke(null);
                if (client == null) continue;
                if (!((Boolean)running.invoke(client))) {
                    event("original_game_stop_observed_no_launcher_request", 5);
                    return;
                }
                if(!stopRequested&&nativeEvents&&terminationSignal()==15){stopRequested=true;event("delivered_SIGTERM_cooperative_original_stop_requested",5);stop.invoke(client);}
                Object current = screen.get(client);
                String name = current == null ? "none" : FabricNames.name(current);
                if (!name.equals(previous)) { event("actual_screen_" + name, 0); previous = name; }
                boolean world = level.get(client) != null && player.get(client) != null;
                if (world != worldBefore) {
                    event(world ? "actual_client_world_and_player_present" : "actual_client_world_and_player_cleared", world ? 6 : 7);
                    worldBefore=world;
                }
                if (!titleObserved && name.equals("euw") && overlay.get(client) == null) {
                    if (!firstTitle) { firstTitle=true;event("actual_title_first_seen_no_loading_overlay",8); }
                    if (++stable >= 3) {
                        titleObserved = true;
                        event("actual_title_screen_stable_no_loading_overlay", 4);
                        if (diagnostic) {
                            stopRequested = true;
                            event("diagnostic_normal_client_stop_requested", 5);
                            stop.invoke(client);
                            return;
                        }
                        if(System.getProperty("ps4java.launch.mode","interactive").equals("world-diagnostic"))performance.openDemoWorld(client,current);
                        else event("interactive_title_kept_open_until_original_game_quit", 0);
                    }
                } else if (!titleObserved) stable = 0;
                long now=System.nanoTime();
                long observerBegun=now;GameplayPatches.report(loader,System.out,now);performance.observe(client,current,world,now);performance.observationCost(System.nanoTime()-observerBegun);
                if (now>=nextMetric) {
                    Runtime memory=Runtime.getRuntime();
                    long gcCount=0,gcMillis=0,renderCpu=-1;boolean gcAvailable=true,cpuAvailable=false;
                    try { for(GarbageCollectorMXBean bean:ManagementFactory.getGarbageCollectorMXBeans()) {
                        long countValue=bean.getCollectionCount(),timeValue=bean.getCollectionTime();
                        if(countValue<0||timeValue<0)gcAvailable=false;else {gcCount+=countValue;gcMillis+=timeValue;}
                    }}catch(Throwable unavailable){gcAvailable=false;}
                    String renderTop=WorldPerformanceObserver.renderStack().replace('"','_').replace('\\','_');
                    try {Thread render=WorldPerformanceObserver.renderThread();ThreadMXBean tm=ManagementFactory.getThreadMXBean();cpuAvailable=render!=null&&tm.isThreadCpuTimeSupported()&&tm.isThreadCpuTimeEnabled();if(cpuAvailable){renderCpu=tm.getThreadCpuTime(render.getId());cpuAvailable=renderCpu>=0;}}catch(Throwable unavailable){cpuAvailable=false;}
                    if(!gcAvailable){gcCount=-1;gcMillis=-1;}

                    System.out.println("REAL_MINECRAFT_METRIC {\"elapsedMs\":"+((now-startedNanos)/1_000_000L)+
                        ",\"heapUsedBytes\":"+(memory.totalMemory()-memory.freeMemory())+
                        ",\"heapCommittedBytes\":"+memory.totalMemory()+",\"heapMaxBytes\":"+memory.maxMemory()+
                        ",\"minecraftFps\":"+fps.invoke(client)+",\"minecraftFrameTimeNs\":"+frameTime.invoke(client)+
                        ",\"worldAndPlayerPresent\":"+world+",\"titleObserved\":"+titleObserved+",\"gcTimeAvailable\":"+gcAvailable+",\"gcCollectionCount\":"+gcCount+",\"gcCollectionTimeMs\":"+gcMillis+",\"renderCpuTimeAvailable\":"+cpuAvailable+",\"renderThreadCpuNs\":"+renderCpu+",\"renderStackSample\":\""+renderTop+"\"}");
                    System.out.flush();nextMetric=now+10_000_000_000L;
                }
            }
        } catch (Throwable problem) {
            event("observer_failed_" + FabricNames.name(problem), 0);
            problem.printStackTrace(System.err);
        }
    }
    private static String required(Properties p, String key) {
        String value = p.getProperty(key);
        if (value == null || value.length() > 4096 || value.indexOf('\0') >= 0)
            throw new IllegalArgumentException("Invalid launch property " + key);
        return value;
    }
    // Use the real GLFW resolver, as in the existing GPU window tests.
    private static AutoCloseable openGlProvider(ClassLoader loader) throws ReflectiveOperationException {
        Class<?> gl = Class.forName("org.lwjgl.opengl.GL", true, loader);
        Method current = FabricNames.getMethod(gl,"getFunctionProvider");
        if (current.invoke(null) != null) return () -> {};
        Class<?> providerType = Class.forName("org.lwjgl.system.FunctionProvider", true, loader);
        Class<?> glfw = Class.forName("org.lwjgl.glfw.GLFW", true, loader);
        Object provider = Proxy.newProxyInstance(loader, new Class<?>[]{providerType}, (proxy, method, arguments) -> {
            if (method.getDeclaringClass() == Object.class) {
                if (method.getName().equals("equals")) return proxy == arguments[0];
                if (method.getName().equals("hashCode")) return System.identityHashCode(proxy);
                return "PS4 Java GLFW OpenGL provider";
            }
            if (!method.getName().equals("getFunctionAddress") || method.getParameterCount() != 1)
                throw new UnsupportedOperationException(method.toString());
            try { return FabricNames.getMethod(glfw,"glfwGetProcAddress", method.getParameterTypes()).invoke(null, arguments); }
            catch (InvocationTargetException error) { throw error.getCause(); }
        });
        FabricNames.getMethod(gl,"create", providerType).invoke(null, provider);
        if (current.invoke(null) != provider) throw new IllegalStateException("OpenGL provider ownership");
        event("real_glfw_opengl_provider_installed", 0);
        return () -> {
            if (current.invoke(null) == provider) {
                FabricNames.getMethod(gl,"setCapabilities", Class.forName("org.lwjgl.opengl.GLCapabilities", false, loader)).invoke(null, new Object[]{null});
                FabricNames.getMethod(gl,"destroy").invoke(null);
                event("owned_glfw_opengl_provider_released", 0);
            }
        };
    }
    private static AutoCloseable openAudioProvider(ClassLoader loader)throws ReflectiveOperationException {
        Class<?> alc=Class.forName("org.lwjgl.openal.ALC",true,loader);
        Method current=FabricNames.getMethod(alc,"getFunctionProvider");Object provider;
        try {provider=current.invoke(null);}catch(InvocationTargetException unavailable){
            if(!(unavailable.getCause() instanceof IllegalStateException))throw unavailable;
            FabricNames.getMethod(alc,"create").invoke(null);provider=current.invoke(null);
        }
        if(!FabricNames.name(provider).equals("org.lwjgl.openal.OrbisOpenALLibrary"))throw new IllegalStateException("Unexpected OpenAL provider");
        final Object owned=provider;event("persistent_original_OpenAL_provider_installed",0);
        return ()->{try {if(current.invoke(null)==owned){FabricNames.getMethod(alc,"destroy").invoke(null);event("owned_OpenAL_provider_released_after_game",0);}}catch(InvocationTargetException gone){if(!(gone.getCause() instanceof IllegalStateException))throw gone;}};
    }
    public static void legacyCheckpoint(int value){checkpoint(value);}
    public static int legacyTerminationSignal(){return terminationSignal();}
    public static AutoCloseable legacyGlProvider()throws ReflectiveOperationException{return openGlProvider(RealMinecraftStart.class.getClassLoader());}
    public static AutoCloseable legacyAudioProvider()throws ReflectiveOperationException{return openAudioProvider(RealMinecraftStart.class.getClassLoader());}
    public static int run(String configuration,String log,boolean events)throws Throwable{
        try{if(Boolean.getBoolean("ps4java.legacy189"))return LegacyGame.run(configuration,log,events);return runInternal(configuration,log,events);}catch(Throwable failure){org.ps4java.auth.LauncherAccount.logFailure(failure,log+".startup-failure");throw failure;}
    }
    private static int runInternal(String configuration, String log, boolean events) throws Throwable {
        ended.set(false); titleObserved = renderLoopObserved = stopRequested = false;
        nativeEvents = events;TransitionHooks.nativeEvents=events;startedNanos=System.nanoTime();
        String launchMode=System.getProperty("ps4java.launch.mode","interactive");
        if(!launchMode.equals("interactive")&&!launchMode.equals("diagnostic")&&!launchMode.equals("world-diagnostic"))throw new IllegalArgumentException("Launch mode");
        diagnostic=launchMode.equals("diagnostic");
        org.ps4java.services.TrustedHttps.configure();
        org.ps4java.services.OfficialGameInstall.verify(Path.of("/data/ps4java/launcher/v1"));
        Path file = Path.of(configuration).toRealPath();
        if (!Files.isRegularFile(file) || Files.size(file) > 65536)
            throw new IOException("Launch configuration bounds");
        Properties p = new Properties();
        try (Reader reader = Files.newBufferedReader(file, StandardCharsets.UTF_8)) { p.load(reader); }
        if (!required(p, "version").equals("1.20.1"))
            throw new IllegalArgumentException("Validated native 1.20.1 installation required");
        int count = Integer.parseInt(required(p, "library.count"));
        if (count < 1 || count > 96) throw new IllegalArgumentException("Library count");
        URL[] urls = new URL[count + 3];
        urls[count+2]=Path.of("/app0/runtime/ps4-gameplay-compat.jar").toUri().toURL();
        urls[count+1]=Path.of("/app0/runtime/ps4-netty-world-probe.jar").toUri().toURL();
        urls[0] = Path.of(required(p, "client")).toRealPath().toUri().toURL();
        for (int i = 0; i < count; ++i) {
            Path library = Path.of(required(p, "library." + i)).toRealPath();
            if (!Files.isRegularFile(library)) throw new IOException("Missing library");
            urls[i + 1] = library.toUri().toURL();
        }
        Path game = InstanceSelection.game(Path.of(required(p, "gameDir")).toRealPath());
        Path assets = Path.of(required(p, "assetsDir")).toRealPath();
        if (!Files.isDirectory(game) || !Files.isRegularFile(assets.resolve("indexes/5.json")))
            throw new IOException("Game or asset root missing");
        StreamingPolicy.configure(game);
        InstanceSelection.fabric(p);
        int seconds = Integer.parseInt(required(p, "deadline.seconds"));
        if (seconds < 30 || seconds > 900) throw new IllegalArgumentException("Deadline bounds");
        org.ps4java.auth.LaunchIdentity identity=org.ps4java.auth.LauncherAccount.game(InstanceSelection.demo());
        PrintStream savedOut = System.out, savedErr = System.err;
        ClassLoader savedLoader = Thread.currentThread().getContextClassLoader();
        try (PrintStream output = new PrintStream(InstanceSelection.output(log,game), true, StandardCharsets.UTF_8)) {
            System.setOut(output); System.setErr(output);
            String[] arguments = { "--username", "PS4JavaDemo", "--version", "1.20.1",
                "--gameDir", game.toString(), "--assetsDir", assets.toString(), "--assetIndex", "5",
                "--uuid", UUID.nameUUIDFromBytes("OfflinePlayer:PS4JavaDemo".getBytes(StandardCharsets.UTF_8)).toString().replace("-", ""), "--accessToken", "",
                "--userType", "legacy", "--versionType", "release", "--width", System.getProperty("ps4java.width","1280"),
                "--height", System.getProperty("ps4java.height","720"), "--demo", "--disableMultiplayer", "--disableChat" };
            arguments=identity.arguments(arguments);
            System.setOut(identity.guarded(output));System.setErr(identity.guarded(output));
            System.out.println("ORBIS_ACCOUNT_MODE "+identity.gameMode()+" ownershipVerified="+identity.ownershipVerified());
            System.setProperty("log4j.configurationFile", Path.of(required(p,"log4j.configuration")).toUri().toString());
            boolean fabric = "fabric".equals(System.getProperty("ps4java.instance.loader","vanilla"));
            URLClassLoader vanilla = fabric ? null : ChunkProfileLoader.create(urls,RealMinecraftStart.class.getClassLoader());
            ClassLoader loader = fabric ? org.ps4java.fabric.FabricBoot.prepareAndInitialize(urls,
                Path.of(required(p,"fabric.client")),required(p,"fabric.client.sha256"),arguments) : vanilla;
            try(AutoCloseable session = vanilla == null ? () -> {} : vanilla) {

            Thread.currentThread().setContextClassLoader(loader);
            // Fresh game-only logging configuration follows the redirected stream.
            String logging = p.getProperty("log4j.configuration");
            if (logging != null) {
                Class<?> configurator = Class.forName("org.apache.logging.log4j.core.config.Configurator", true, loader);
                FabricNames.getMethod(configurator,"reconfigure", java.net.URI.class).invoke(null, Path.of(logging).toUri());
            }
            event("launch_inputs_opened", 1);
            if(Boolean.getBoolean("ps4java.developer"))HeapExperiment.run();
            if(Boolean.getBoolean("ps4java.developer")){
            try { CpuScaling.run(); } catch(java.util.concurrent.TimeoutException bounded){event("cpu_scaling_budget_exceeded_no_game_speed_claim",0);}
            Class<?> nettyProbe=Class.forName("org.ps4java.launch.NettyWorldProbe",true,loader);
            if(!Integer.valueOf(1).equals(FabricNames.getMethod(nettyProbe,"run").invoke(null)))throw new IllegalStateException("Real Netty channel preflight failed");
            } else event("legacy_Java_JNI_crypto_GPU_compatibility_suites_skipped_gameplay_mode",0);
            event(diagnostic?"mode_diagnostic_automatic_title_test":launchMode.equals("world-diagnostic")?"mode_world_diagnostic_bounded_loading":"mode_interactive_manual_game_quit",0);

            WorldPerformanceObserver.nativeEvents=events;
            ChunkTimings.configure(events,startedNanos);
            Thread observer = new Thread(() -> observe(loader, seconds), "PS4 Java title observer");
            observer.setDaemon(true); observer.start();
            try (AutoCloseable audioProvider = openAudioProvider(loader); AutoCloseable provider = openGlProvider(loader)) {
                if(fabric){event("genuine_Fabric_Knot_client_invoked",2);org.ps4java.fabric.FabricBoot.launch(loader);}
                else {
                    Class<?> main=Class.forName("net.minecraft.client.main.Main",true,loader);
                    if(main.getClassLoader()!=loader)throw new SecurityException("Client loader shadowed");
                    event(identity.ownershipVerified()?"official_main_invoked_verified_ownership":"official_main_invoked_official_demo",2);
                    FabricNames.getMethod(main,"main",String[].class).invoke(null,(Object)arguments);
                }
                event("official_main_returned", 0);
            } catch (InvocationTargetException error) {
                Throwable actual = error.getCause();
                event("official_main_threw_" + FabricNames.name(actual), 0);
                actual.printStackTrace(System.err);
                throw actual;
            } finally { ended.set(true); observer.join(3000); }
            event(titleObserved ? "title_observed" : "title_not_verified", 0);
            return diagnostic ? (titleObserved && stopRequested ? 0 : 1) : 0;
            }
        } catch(Throwable failure){
            try(PrintStream error=new PrintStream(InstanceSelection.output(log+".failure",game),true,StandardCharsets.UTF_8)){failure.printStackTrace(identity.guarded(error));}
            throw failure;
        } finally {
            Thread.currentThread().setContextClassLoader(savedLoader);
            System.setOut(savedOut); System.setErr(savedErr);identity.close();
        }
    }
    public static void main(String[] args) throws Throwable {
        if (args.length != 2) throw new IllegalArgumentException("Config and log required");
        int result = run(args[0], args[1], false);
        if (result != 0) throw new IllegalStateException("Title not verified");
    }
}
