package dev.ps4java.controller;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;

public final class ControllerConfig {
    public boolean enabled = true;
    public double sensitivity = 1;
    public boolean invert_y = false;
    public double deadzone = .18;
    public double gui_speed = 800;
    // GLFW gamepad buttons 0..14; 15 and 16 are virtual left/right trigger buttons.
    public Map<String, Integer> bindings = defaults();
    private static Map<String, Integer> defaults() {
        Map<String, Integer> map = new LinkedHashMap<>();
        map.put("jump", 0); map.put("sneak", 1); map.put("inventory", 2); map.put("sprint", 9);
        map.put("pause", 7); map.put("use", 15); map.put("attack", 16);
        map.put("gui_confirm", 0); map.put("gui_secondary", 2); map.put("gui_back", 1);
        return map;
    }
    public void normalize() {
        sensitivity = InputMath.clamp(sensitivity, .1, 5);
        deadzone = InputMath.clamp(deadzone, 0, .5);
        gui_speed = InputMath.clamp(gui_speed, 100, 2400);
        Map<String, Integer> configured = bindings == null ? Map.of() : bindings;
        Map<String, Integer> normalized = defaults();
        for (var item : configured.entrySet()) if (normalized.containsKey(item.getKey()) && item.getValue() != null && item.getValue() >= 0 && item.getValue() <= 16) normalized.put(item.getKey(), item.getValue());
        bindings = normalized;
    }
    public static ControllerConfig load(Path path) {
        Gson gson = new GsonBuilder().setPrettyPrinting().create();
        ControllerConfig config = new ControllerConfig();
        try {
            if (Files.isRegularFile(path)) {
                if (Files.size(path) > 65536) throw new IllegalArgumentException("Controller configuration exceeds 64 KiB");
                ControllerConfig loaded = gson.fromJson(Files.readString(path, StandardCharsets.UTF_8), ControllerConfig.class);
                if (loaded != null) config = loaded;
            } else {
                Files.createDirectories(path.getParent()); Files.writeString(path, gson.toJson(config), StandardCharsets.UTF_8);
            }
        } catch (Exception failure) { ControllerMod.LOGGER.warn("Controller settings could not be read; using defaults ({})", failure.getClass().getSimpleName()); }
        config.normalize(); return config;
    }
}
