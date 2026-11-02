import java.io.*;
import java.nio.charset.StandardCharsets;
/** Route this bounded pregame benchmark to its own run-specific evidence file. */
public final class PerformanceBenchmarkCapture {
    public static int run(String path) throws Exception {
        if(!path.matches("/data/ps4java/gpu-probe/v164-[0-9]+-cpu-benchmarks[.]jsonl"))
            throw new IllegalArgumentException("Benchmark output scope");
        PrintStream previousOut=System.out,previousErr=System.err;
        try(PrintStream output=new PrintStream(new FileOutputStream(path),true,StandardCharsets.UTF_8)) {
            System.setOut(output);System.setErr(output);
            output.println("CPU_BENCHMARK_CONTEXT {\"appVersion\":\"1.64\",\"processors\":"+Runtime.getRuntime().availableProcessors()+",\"synthetic\":true,\"jitEnabled\":false}");
            return JitArithmeticBenchmark.run();
        } finally { System.setOut(previousOut);System.setErr(previousErr); }
    }
}
