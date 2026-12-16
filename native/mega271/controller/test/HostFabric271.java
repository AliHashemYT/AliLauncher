/* AliLauncher, created and maintained by AliHashemYT. PC check, never shipped: starts real Minecraft through the
 * console's FabricLaunch or, when that says so, through the fixes of the route without Fabric, with Windows natives.
 * Usage: HostFabric271 <stage> <gameDir> <assets> <assetIndex> <version> <type> */
package org.alilauncher.port263;

import java.nio.file.*;

public final class HostFabric271 {
    public static void main(String[] a) throws Throwable {
        System.setProperty("alilauncher.fabric.root", a[0]);
        System.setProperty("alilauncher.game25.version", a[4]);
        Path game = Path.of(a[1]).toAbsolutePath();
        Files.createDirectories(game);
        String[] arguments = {"--version", a[4], "--versionType", a[5], "--gameDir", game.toString(), "--assetsDir", a[2],
            "--assetIndex", a[3], "--accessToken", "0", "--username", "AliHostTest", "--width", "854", "--height", "480"};
        GameDistances.apply(game);
        OptionsGuard.apply(game);
        if (FabricLaunch.wanted(game)) { FabricLaunch.run(game, arguments); return; }
        System.out.println("HOST271 without Fabric");
        TransientBufferFix.install();
        JnaBootstrapFix.install();
        IoPoolCap.install();
        if (PipelineCompileLock.install()) System.setProperty("max.bg.threads", "3");
        Class.forName("net.minecraft.client.main.Main").getMethod("main", String[].class).invoke(null, (Object) arguments);
    }
}
