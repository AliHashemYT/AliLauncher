/* AliLauncher — created and maintained by AliHashemYT.
 * 2.68 PC check: starts real Minecraft 26.4 through the same FabricLaunch path the console uses
 * (pinned loader jars, default mods, KnotHooks, FabricRoots), with Windows LWJGL natives.
 * Usage: java -cp <classes;mc classpath> org.alilauncher.port263.HostFabric26 <stage> <gameDir> <assets> <assetIndex> */
package org.alilauncher.port263;

import java.nio.file.Path;

public final class HostFabric26 {
    public static void main(String[] a) throws Throwable {
        System.setProperty("alilauncher.fabric.root", a[0]);
        Path game = Path.of(a[1]).toAbsolutePath();
        java.nio.file.Files.createDirectories(game);
        if (!FabricLaunch.wanted(game)) throw new IllegalStateException("fallback chose vanilla");
        FabricLaunch.run(game, new String[]{"--version", "26.4", "--gameDir", game.toString(), "--assetsDir", a[2],
            "--assetIndex", a[3], "--accessToken", "0", "--username", "AliHostTest", "--width", "854", "--height", "480"});
    }
}
