"""Preserve162 Java lifecycle/provider; lower sampling cost and add real GC data."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
new=HERE/'RealMinecraftStart.java';assert not new.exists();t=(ROOT/'native/minecraft-interactive-v1/v2/RealMinecraftStart.java').read_text()
t=t.replace('import java.util.*;','import java.util.*;\nimport java.lang.management.*;')
t=t.replace('Thread.sleep(titleObserved ? 1000 : 200);','Thread.sleep(2000);').replace('if (++stable >= 25)','if (++stable >= 3)')
a='                    Runtime memory=Runtime.getRuntime();';assert t.count(a)==1
b='''                    Runtime memory=Runtime.getRuntime();
                    long gcCount=0,gcMillis=0,renderCpu=-1;boolean gcAvailable=true,cpuAvailable=false;
                    try { for(GarbageCollectorMXBean bean:ManagementFactory.getGarbageCollectorMXBeans()) {
                        long countValue=bean.getCollectionCount(),timeValue=bean.getCollectionTime();
                        if(countValue<0||timeValue<0)gcAvailable=false;else {gcCount+=countValue;gcMillis+=timeValue;}
                    }}catch(Throwable unavailable){gcAvailable=false;}
                    String renderTop="unavailable";
                    try { for(Thread thread:Thread.getAllStackTraces().keySet()) if(thread.getName().equals("Render thread")) {
                        StackTraceElement[] stack=thread.getStackTrace();StringBuilder text=new StringBuilder();
                        for(int i=0;i<Math.min(8,stack.length);++i){if(i>0)text.append(" | ");text.append(stack[i].getClassName()).append('.').append(stack[i].getMethodName());}
                        renderTop=text.toString().replace('"','_').replace('\\\\','_');
                        ThreadMXBean threads=ManagementFactory.getThreadMXBean();cpuAvailable=threads.isThreadCpuTimeSupported()&&threads.isThreadCpuTimeEnabled();
                        if(cpuAvailable){renderCpu=threads.getThreadCpuTime(thread.getId());cpuAvailable=renderCpu>=0;}
                        break;
                    }}catch(Throwable unavailable){cpuAvailable=false;}
                    if(!gcAvailable){gcCount=-1;gcMillis=-1;}
'''
t=t.replace(a,b)
a='",\\"worldAndPlayerPresent\\":"+world+",\\"titleObserved\\":"+titleObserved+"}");';assert t.count(a)==1
b='",\\"worldAndPlayerPresent\\":"+world+",\\"titleObserved\\":"+titleObserved+",\\"gcTimeAvailable\\":"+gcAvailable+",\\"gcCollectionCount\\":"+gcCount+",\\"gcCollectionTimeMs\\":"+gcMillis+",\\"renderCpuTimeAvailable\\":"+cpuAvailable+",\\"renderThreadCpuNs\\":"+renderCpu+",\\"renderStackSample\\":\\""+renderTop+"\\"}");'
t=t.replace(a,b);new.write_text(t)
old=ROOT/'native/minecraft-interactive-v1/build-reference-v2.py';p=HERE/'build-reference.py';assert not p.exists();s=old.read_text().replace('minecraft-interactive-java-reference-v2','minecraft-world-java-reference-v1').replace('java-minecraft-text-image-v2','java-minecraft-world-image-v3').replace("source=HERE/'v2/RealMinecraftStart.java'","source=HERE/'RealMinecraftStart.java'")
s=s.replace("'-XDstringConcat=inline','-d',classes,source","'--add-modules','java.management','-XDstringConcat=inline','-d',classes,source")
s=s.replace("titleStableObservations=25","titleStableObservations=3")
p.write_text(s);print(str(p))
