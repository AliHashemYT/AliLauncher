"""Create a new source overlay; preserve provider/game arguments/native checkpoints."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def edit(t,a,b):
 assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 source=ROOT/'native/minecraft-world-v1/RealMinecraftStart.java';target=HERE/'RealMinecraftStart.java';assert not target.exists();t=source.read_text(encoding='utf-8')
 a=t.index('    private static boolean inActualRenderLoop()');b=t.index('    private static void observe(',a)
 t=t[:a]+'''    private static boolean inActualRenderLoop() {
        return WorldPerformanceObserver.inActualRenderLoop();
    }
'''+t[b:]
 t=edit(t,'            long nextMetric = 0;','            long nextMetric = 0;\n            WorldPerformanceObserver performance=new WorldPerformanceObserver(startedNanos,System.getProperty("ps4java.launch.mode","interactive"),Integer.getInteger("ps4java.world.diagnostic.seconds",180),System.out);')
 a='                long now=System.nanoTime();';t=edit(t,a,a+'\n                long observerBegun=now;performance.observe(client,current,world,now);performance.observationCost(System.nanoTime()-observerBegun);')
 a=t.index('                    String renderTop="unavailable";');b=t.index('                    if(!gcAvailable)',a)
 t=t[:a]+'''                    String renderTop=WorldPerformanceObserver.renderStack().replace('"','_').replace('\\\\','_');
                    try {Thread render=WorldPerformanceObserver.renderThread();ThreadMXBean tm=ManagementFactory.getThreadMXBean();cpuAvailable=render!=null&&tm.isThreadCpuTimeSupported()&&tm.isThreadCpuTimeEnabled();if(cpuAvailable){renderCpu=tm.getThreadCpuTime(render.getId());cpuAvailable=renderCpu>=0;}}catch(Throwable unavailable){cpuAvailable=false;}
'''+t[b:]
 t=edit(t,'if(!launchMode.equals("interactive")&&!launchMode.equals("diagnostic"))','if(!launchMode.equals("interactive")&&!launchMode.equals("diagnostic")&&!launchMode.equals("world-diagnostic"))')
 t=edit(t,'event(diagnostic?"mode_diagnostic_automatic_title_test":"mode_interactive_manual_game_quit",0);','event(diagnostic?"mode_diagnostic_automatic_title_test":launchMode.equals("world-diagnostic")?"mode_world_diagnostic_bounded_loading":"mode_interactive_manual_game_quit",0);')
 assert 'Thread.getAllStackTraces()' not in t
 def provider(x):return x[x.index('    private static AutoCloseable openGlProvider'):x.index('    public static int run(')]
 assert provider(t)==provider(source.read_text(encoding='utf-8'))
 target.write_text(t,encoding='utf-8');print(target)
if __name__=='__main__':main()
