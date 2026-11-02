package dev.ps4java.controller;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class ControllerMod implements ClientModInitializer {
    public static final Logger LOGGER = LoggerFactory.getLogger("ps4java_controller");
    public static final GamepadBridge BRIDGE = new GamepadBridge();
    @Override public void onInitializeClient() {
        BRIDGE.configure(ControllerConfig.load(FabricLoader.getInstance().getConfigDir().resolve("ps4java-controller.json")));
        LOGGER.info("GLFW controller bridge loaded for Minecraft 1.20.1; native PS4 runtime is unavailable.");
    }
}
