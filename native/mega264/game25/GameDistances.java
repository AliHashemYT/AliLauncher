/* AliLauncher — created and maintained by AliHashemYT.
 * 2.64: console-sized view distances for game25 instances, set once per instance.
 *
 * 26.4 starts on the "fancy" graphics preset, which sets render distance 16 and simulation distance 12
 * (about 1,089 chunks to generate and mesh around the player) and is applied again at every start
 * (Minecraft.<init> calls applyGraphicsPreset with the saved preset). A 1.6 GHz Jaguar running Java 25 on
 * C1 cannot keep up. So the preset becomes "custom" (keeps every other fancy setting, and apply() does
 * nothing for it) with distances 8 / 6 (about 289 chunks), once:
 *  - no options.txt yet: a new one with the client's data version and those three keys (Minecraft fills
 *    in the rest without running its options data fixes);
 *  - options.txt still on fancy (or no preset line, which loads as fancy) at 16 and 12: those lines change;
 *  - anything else (the player chose a preset or distances): left alone.
 * A marker file records that this ran, so a value the player sets later, even 16, is never
 * changed again. Failure only logs: it never stops the game from starting. */
package org.alilauncher.port263;

import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.ArrayList;
import java.util.List;

public final class GameDistances {
    static final int RENDER = 8, SIMULATION = 6, DEFAULT_RENDER = 16, DEFAULT_SIMULATION = 12;
    static final String MARKER = ".alilauncher-game25-distances-v1";
    static final String PRESET_LINE = "graphicsPreset:\"custom\"";
    private GameDistances() {}

    public static void apply(Path game) {
        try { System.out.println("ALI264 distances: " + change(game)); }
        catch (Exception failure) { System.out.println("ALI264 distances: unchanged (" + failure + ")"); }
    }

    /** Returns what was done; package-private for the host test. */
    static String change(Path game) throws Exception {
        Path marker = game.resolve(MARKER), options = game.resolve("options.txt");
        if (Files.exists(marker, LinkOption.NOFOLLOW_LINKS)) return "already applied";
        String result;
        if (!Files.exists(options, LinkOption.NOFOLLOW_LINKS)) {
            String version = dataVersion();
            write(options, (version == null ? "" : "version:" + version + "\n") + PRESET_LINE + "\nrenderDistance:" + RENDER + "\nsimulationDistance:" + SIMULATION + "\n");
            result = "new options.txt custom " + RENDER + "/" + SIMULATION + (version == null ? " (no data version)" : "");
        } else {
            if (!Files.isRegularFile(options, LinkOption.NOFOLLOW_LINKS) || Files.size(options) > (1 << 20)) return "options.txt not a plain file, left alone";
            List<String> lines = new ArrayList<>(Files.readAllLines(options, StandardCharsets.UTF_8));
            int render = -1, simulation = -1, preset = -1;
            for (int i = 0; i < lines.size(); i++) {
                String l = lines.get(i);
                if (l.equals("graphicsPreset:\"fancy\"")) preset = preset == -1 ? i : -2;
                else if (l.startsWith("graphicsPreset:")) preset = -2;
                if (l.equals("renderDistance:" + DEFAULT_RENDER)) render = i;
                else if (l.startsWith("renderDistance:")) render = -2;
                if (l.equals("simulationDistance:" + DEFAULT_SIMULATION)) simulation = i;
                else if (l.startsWith("simulationDistance:")) simulation = -2;
            }
            if (render < 0 || simulation < 0 || preset == -2) result = "player values kept";
            else {
                lines.set(render, "renderDistance:" + RENDER);
                lines.set(simulation, "simulationDistance:" + SIMULATION);
                if (preset >= 0) lines.set(preset, PRESET_LINE); else lines.add(PRESET_LINE);
                write(options, String.join("\n", lines) + "\n");
                result = "defaults lowered to " + RENDER + "/" + SIMULATION;
            }
        }
        write(marker, "schema=1\nrender=" + RENDER + "\nsimulation=" + SIMULATION + "\n");
        return result;
    }

    /* The client's world_version from its version.json, or null. */
    static String dataVersion() {
        try (var in = GameDistances.class.getClassLoader().getResourceAsStream("version.json")) {
            if (in == null) return null;
            var m = java.util.regex.Pattern.compile("\"world_version\"\\s*:\\s*([0-9]{1,9})").matcher(new String(in.readNBytes(1 << 16), StandardCharsets.UTF_8));
            return m.find() ? m.group(1) : null;
        } catch (Exception e) { return null; }
    }

    /* Whole file or nothing: a sibling temporary file, then one rename. */
    private static void write(Path target, String body) throws Exception {
        Path temporary = target.resolveSibling(target.getFileName() + ".ali-tmp");
        Files.deleteIfExists(temporary);
        Files.writeString(temporary, body, StandardCharsets.UTF_8, StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE, StandardOpenOption.SYNC);
        Files.move(temporary, target, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
    }
}
