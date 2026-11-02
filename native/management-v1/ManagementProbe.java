import java.lang.management.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Bounded automatic JVM-management check; no remote JMX server is started. */
public final class ManagementProbe {
    static int checks;
    static void require(boolean condition, String label) {
        checks++;
        if (!condition) throw new AssertionError(label);
    }
    public static int run() throws Exception {
        checks = 0;
        RuntimeMXBean runtime = ManagementFactory.getRuntimeMXBean();
        require(runtime.getVmName() != null && !runtime.getVmName().isEmpty(), "VM name");
        require(runtime.getSpecVersion().equals("17"), "Java specification");
        long uptime = runtime.getUptime();
        require(uptime >= 0 && runtime.getStartTime() > 0, "VM time");
        require(runtime.getUptime() >= uptime, "monotonic uptime");
        require(runtime.getInputArguments() != null, "VM arguments");
        MemoryMXBean memory = ManagementFactory.getMemoryMXBean();
        MemoryUsage heap = memory.getHeapMemoryUsage();
        require(heap.getUsed() >= 0 && heap.getCommitted() >= heap.getUsed(), "heap accounting");
        require(heap.getMax() == -1 || heap.getMax() >= heap.getCommitted(), "heap maximum");
        require(!ManagementFactory.getMemoryPoolMXBeans().isEmpty(), "memory pools");
        require(!ManagementFactory.getGarbageCollectorMXBeans().isEmpty(), "garbage collectors");
        ClassLoadingMXBean classes = ManagementFactory.getClassLoadingMXBean();
        require(classes.getLoadedClassCount() > 0, "loaded classes");
        require(classes.getTotalLoadedClassCount() >= classes.getLoadedClassCount(), "class totals");
        ThreadMXBean threads = ManagementFactory.getThreadMXBean();
        long id = Thread.currentThread().getId();
        require(threads.getThreadCount() > 0, "thread count");
        require(threads.getThreadInfo(id) != null, "current thread info");
        require(Arrays.stream(threads.getAllThreadIds()).anyMatch(n -> n == id), "current thread ID");
        AtomicBoolean workerPassed = new AtomicBoolean();
        Thread worker = new Thread(() -> {
            workerPassed.set(ManagementFactory.getThreadMXBean().getThreadInfo(Thread.currentThread().getId()) != null);
        }, "ps4-management-check");
        worker.start();
        worker.join(5000);
        require(!worker.isAlive() && workerPassed.get(), "worker management query");
        OperatingSystemMXBean os = ManagementFactory.getOperatingSystemMXBean();
        require(os.getAvailableProcessors() > 0, "processor count");
        require(os.getName() != null && os.getArch() != null, "platform strings");
        require(ManagementFactory.getPlatformMXBeans(BufferPoolMXBean.class) != null, "buffer pools");
        require(ManagementFactory.getPlatformMBeanServer().isRegistered(runtime.getObjectName()), "local MBean registration");
        return checks;
    }
    public static void main(String[] args) throws Exception {
        int count = run();
        System.out.println("{\"status\":\"passed\",\"checks\":" + count + "}");
    }
}
