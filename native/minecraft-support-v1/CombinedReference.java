public final class CombinedReference {
    public static void main(String[] args) {
        int libraries = MinecraftLibrariesProbe.run();
        int libraryChecks = MinecraftLibrariesProbe.checks;
        int support = MinecraftSupportProbe.run();
        System.out.println("COMBINED_RESULT {\"libraries\":" + libraries + ",\"libraryChecks\":" + libraryChecks +
                ",\"support\":" + support + ",\"supportChecks\":" + MinecraftSupportProbe.checks + "}");
        if (libraries != 255 || libraryChecks != 41 || support != 63 || MinecraftSupportProbe.checks != 35) System.exit(1);
    }
}
