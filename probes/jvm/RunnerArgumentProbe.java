public final class RunnerArgumentProbe {
    public static void main(String[] args) {
        if (args.length != 4 || !args[0].equals("rocket\ud83d\ude80") ||
            !args[1].equals("\u4e2d\u6587") || !args[2].isEmpty() ||
            !args[3].equals("test value")) throw new IllegalArgumentException("argument conversion failed");
    }
}
