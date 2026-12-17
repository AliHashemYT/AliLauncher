package com.sun.management.internal;

import com.sun.management.*;
import java.lang.management.ManagementFactory;
import java.util.*;
import sun.management.BaseOperatingSystemImpl;
import sun.management.ManagementFactoryHelper;
import sun.management.Util;
import sun.management.spi.PlatformMBeanProvider;

/**
 * AliLauncher by AliHashemYT. The PS4's com.sun.management: plain Java, because the native half of it does not exist there.
 * Mods ask it for VM options (Iris: UseFMA) and for processor and memory numbers (FancyMenu, Spark). Options that are not known
 * are refused as OpenJDK refuses them; numbers the PS4 does not tell are "not available" (-1), never invented.
 */
public final class PlatformMBeanProviderImpl extends PlatformMBeanProvider {
    private static final HotSpotDiagnosticMXBean DIAGNOSTIC = new Diagnostic();
    private static OperatingSystemMXBean system;

    @Override public List<PlatformComponent<?>> getPlatformComponentList() {
        return List.of(
            new One<>("com.sun.management:type=HotSpotDiagnostic", HotSpotDiagnosticMXBean.class, Set.of(HotSpotDiagnosticMXBean.class), DIAGNOSTIC),
            new One<>(ManagementFactory.OPERATING_SYSTEM_MXBEAN_NAME, java.lang.management.OperatingSystemMXBean.class,
                Set.of(java.lang.management.OperatingSystemMXBean.class, OperatingSystemMXBean.class, UnixOperatingSystemMXBean.class), system()));
    }

    private static synchronized OperatingSystemMXBean system() {
        if (system == null) system = new Machine();
        return system;
    }

    private static final class One<T> implements PlatformComponent<T> {
        private final String name; private final Class<?> main; private final Set<Class<? extends T>> kinds; private final T bean;
        One(String name, Class<?> main, Set<Class<? extends T>> kinds, T bean) { this.name = name; this.main = main; this.kinds = kinds; this.bean = bean; }
        @Override public Set<Class<? extends T>> mbeanInterfaces() { return kinds; }
        @Override public Set<String> mbeanInterfaceNames() { var s = new HashSet<String>(); for (var k : kinds) s.add(k.getName()); return s; }
        @Override public String getObjectNamePattern() { return name; }
        @Override public boolean isSingleton() { return true; }
        @Override public Map<String, T> nameToMBeanMap() { return Map.of(name, bean); }
    }

    private static final class Diagnostic implements HotSpotDiagnosticMXBean {
        /** What is true of this VM on the PS4's processor (Jaguar: AVX, but neither AVX2 nor FMA). */
        private static final Map<String, String> KNOWN = Map.of("UseFMA", "false", "UseAVX", "1", "UseSSE", "4", "UseCompressedOops", "true",
            "UseZGC", "false", "UseShenandoahGC", "false", "UseG1GC", "false", "EnableDynamicAgentLoading", "false", "DisableAttachMechanism", "true");

        @Override public VMOption getVMOption(String name) {
            String value = KNOWN.get(Objects.requireNonNull(name, "name cannot be null"));
            if ("MaxHeapSize".equals(name)) value = Long.toString(Runtime.getRuntime().maxMemory());
            if (value == null) throw new IllegalArgumentException("VM option \"" + name + "\" does not exist");
            return new VMOption(name, value, false, VMOption.Origin.DEFAULT);
        }
        @Override public List<VMOption> getDiagnosticOptions() { return List.of(); }
        @Override public void setVMOption(String name, String value) { getVMOption(name); throw new IllegalArgumentException("VM Option \"" + name + "\" is not writeable"); }
        @Override public void dumpHeap(String file, boolean live) throws java.io.IOException { throw new java.io.IOException("heap dumps are not available on the PS4"); }
        @Override public javax.management.ObjectName getObjectName() { return Util.newObjectName("com.sun.management:type=HotSpotDiagnostic"); }
    }

    private static final class Machine extends BaseOperatingSystemImpl implements UnixOperatingSystemMXBean {
        Machine() { super(ManagementFactoryHelper.getVMManagement()); }
        @Override public long getCommittedVirtualMemorySize() { return Runtime.getRuntime().totalMemory(); }
        @Override public long getTotalSwapSpaceSize() { return 0; }
        @Override public long getFreeSwapSpaceSize() { return 0; }
        @Override public long getProcessCpuTime() { return -1; }
        @Override public long getTotalMemorySize() { return Runtime.getRuntime().maxMemory(); }
        @Override public long getFreeMemorySize() { Runtime r = Runtime.getRuntime(); return r.maxMemory() - r.totalMemory() + r.freeMemory(); }
        @Override public double getCpuLoad() { return -1; }
        @Override public double getProcessCpuLoad() { return -1; }
        @Override public double getSystemLoadAverage() { return -1; }
        @Override public long getOpenFileDescriptorCount() { return -1; }
        @Override public long getMaxFileDescriptorCount() { return -1; }
    }
}
