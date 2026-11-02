"""Separate interactive session lifecycle from explicit automatic diagnostic mode."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
t=(ROOT/'native/minecraft-gl-provider-v1/RealMinecraftStart.java').read_text()
t=t.replace('    private static volatile boolean stopRequested;','    private static volatile boolean stopRequested;\n    private static boolean diagnostic;\n    private static long startedNanos;')
start=t.index('    private static void observe(');end=t.index('    private static String required(',start)
t=t[:start]+'''    private static void observe(ClassLoader loader, int seconds) {
        try {
            int stable = 0; boolean worldBefore = false;
            String previous = "";
            long deadline = System.nanoTime() + seconds * 1_000_000_000L;
            long nextMetric = 0;
            Field screen = null, overlay = null, level = null, player = null;
            Method instance = null, stop = null, running = null, fps = null, frameTime = null;
            while (!ended.get()) {
                Thread.sleep(titleObserved ? 1000 : 200);
                if (!renderLoopObserved && !inActualRenderLoop()) {
                    if (System.nanoTime() >= deadline) {
                        event("startup_observer_deadline_waiting_for_native_recovery", 0);
                        return; // Native startup watchdog owns recovery; no Java forced exit.
                    }
                    continue;
                }
                if (!renderLoopObserved) {
                    renderLoopObserved = true;
                    event("actual_render_loop_observed", 3);
                    Class<?> minecraft = Class.forName("enn", false, loader);
                    instance = minecraft.getMethod("N"); stop = minecraft.getMethod("p");
                    running = minecraft.getMethod("q");fps=minecraft.getMethod("m");frameTime=minecraft.getMethod("n");
                    screen = minecraft.getField("z");level=minecraft.getField("s");player=minecraft.getField("t");
                    overlay = minecraft.getDeclaredField("aW"); overlay.setAccessible(true);
                    event("responsive_render_loop_startup_watchdog_disarmed", 0);
                }
                Object client = instance.invoke(null);
                if (client == null) continue;
                if (!((Boolean)running.invoke(client))) {
                    event("original_game_stop_observed_no_launcher_request", 5);
                    return;
                }
                Object current = screen.get(client);
                String name = current == null ? "none" : current.getClass().getName();
                if (!name.equals(previous)) { event("actual_screen_" + name, 0); previous = name; }
                boolean world = level.get(client) != null && player.get(client) != null;
                if (world != worldBefore) {
                    event(world ? "actual_client_world_and_player_present" : "actual_client_world_and_player_cleared", world ? 6 : 7);
                    worldBefore=world;
                }
                if (!titleObserved && name.equals("euw") && overlay.get(client) == null) {
                    if (++stable >= 25) {
                        titleObserved = true;
                        event("actual_title_screen_stable_no_loading_overlay", 4);
                        if (diagnostic) {
                            stopRequested = true;
                            event("diagnostic_normal_client_stop_requested", 5);
                            stop.invoke(client);
                            return;
                        }
                        event("interactive_title_kept_open_until_original_game_quit", 0);
                    }
                } else if (!titleObserved) stable = 0;
                long now=System.nanoTime();
                if (now>=nextMetric) {
                    Runtime memory=Runtime.getRuntime();
                    System.out.println("REAL_MINECRAFT_METRIC {\\"elapsedMs\\":"+((now-startedNanos)/1_000_000L)+
                        ",\\"heapUsedBytes\\":"+(memory.totalMemory()-memory.freeMemory())+
                        ",\\"heapCommittedBytes\\":"+memory.totalMemory()+",\\"heapMaxBytes\\":"+memory.maxMemory()+
                        ",\\"minecraftFps\\":"+fps.invoke(client)+",\\"minecraftFrameTimeNs\\":"+frameTime.invoke(client)+
                        ",\\"worldAndPlayerPresent\\":"+world+",\\"titleObserved\\":"+titleObserved+"}");
                    System.out.flush();nextMetric=now+10_000_000_000L;
                }
            }
        } catch (Throwable problem) {
            event("observer_failed_" + problem.getClass().getName(), 0);
            problem.printStackTrace(System.err);
        }
    }
'''+t[end:]
t=t.replace('        nativeEvents = events;','        nativeEvents = events;startedNanos=System.nanoTime();\n        String launchMode=System.getProperty("ps4java.launch.mode","interactive");\n        if(!launchMode.equals("interactive")&&!launchMode.equals("diagnostic"))throw new IllegalArgumentException("Launch mode");\n        diagnostic=launchMode.equals("diagnostic");')
t=t.replace('            event("launch_inputs_opened", 1);','            event("launch_inputs_opened", 1);\n            event(diagnostic?"mode_diagnostic_automatic_title_test":"mode_interactive_manual_game_quit",0);')
t=t.replace('            return titleObserved && stopRequested ? 0 : 1;','            return diagnostic ? (titleObserved && stopRequested ? 0 : 1) : 0;')
p=HERE/'RealMinecraftStart.java';assert not p.exists();p.write_text(t)
builder=(ROOT/'native/minecraft-gl-provider-v1/build-reference.py').read_text().replace('minecraft-real-launch-reference-v5','minecraft-interactive-java-reference-v1')
builder=builder.replace("'-Dorg.lwjgl.opengl.explicitInit=true'","'-Dps4java.launch.mode=diagnostic','-Dorg.lwjgl.opengl.explicitInit=true'")
builder=builder.replace('REAL_MINECRAFT normal_client_stop_requested','REAL_MINECRAFT diagnostic_normal_client_stop_requested')
p=HERE/'build-reference.py';assert not p.exists();p.write_text(builder)
print(str(p))
