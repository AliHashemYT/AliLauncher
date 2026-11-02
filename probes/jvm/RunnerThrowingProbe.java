public final class RunnerThrowingProbe {
    public static void main(String[] args) {
        throw new IllegalStateException("private-test-exception-must-not-appear-in-report");
    }
}
