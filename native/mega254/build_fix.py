"""AliLauncher by AliHashemYT. Compile and exercise the owner-scoped allocation repair."""
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, bind, output, report, run
JDK=ROOT/'.deps/jdk25-host/jdk-25.0.1+8/bin'
GAME='org/alilauncher/port263/Game263.class'
FIX='org/alilauncher/port263/TransientBufferFix.class'


def main():
    game=json.loads((ROOT/'artifacts/minecraft263-game253.json').read_text())
    out=output('alilauncher-transient254')
    print(out,flush=True)
    inputs=game['preflight']
    jars=[Path(r['file']['path']) for r in inputs if r['target'].endswith('.jar')]
    for row in inputs:
        if row['target'].endswith('.jar'): assert bind(row['file']['path'])==row['file']
    old=next(r['file'] for r in inputs if r['target']=='/app0/game263/boot.jar')
    classes=out/'classes'
    cp=os.pathsep.join(map(str,jars))
    steps=[run([JDK/'javac.exe','--release','25','-cp',cp,'-d',classes,HERE/'TransientBufferFix.java',HERE/'PatchBootstrap.java'],out,'compile-ownership-fix')]
    with zipfile.ZipFile(old['path']) as z:
        entry=classes/GAME
        entry.parent.mkdir(exist_ok=True,parents=True)
        entry.write_bytes(z.read(GAME))
    steps.append(run([JDK/'java.exe','-cp',str(classes)+os.pathsep+cp,'PatchBootstrap',entry],out,'wire-verified-entry'))
    jar=out/'boot.jar'
    with zipfile.ZipFile(old['path']) as src,zipfile.ZipFile(jar,'x') as dst:
        for item in src.infolist():
            dst.writestr(item,entry.read_bytes() if item.filename==GAME else src.read(item))
        dst.writestr(zipfile.ZipInfo(FIX,(1980,1,1,0,0,0)),(classes/FIX).read_bytes())
    with zipfile.ZipFile(jar) as z,zipfile.ZipFile(old['path']) as src:
        assert set(z.namelist())-set(src.namelist())=={FIX}
        assert [n for n in src.namelist() if src.read(n)!=z.read(n)]==[GAME]
    # Exercise actual game class definition from the official client under its normal application loader.
    test=out/'Reference.java'
    test.write_text("""import java.util.*;
import org.alilauncher.port263.TransientBufferFix;
public class Reference {
 public static void main(String[] args)throws Exception {
  TransientBufferFix.install();
  Class<?> c=Class.forName("com.mojang.renderpearl.backend.vulkan.VulkanTransientMemory", false, Reference.class.getClassLoader());
  if(c.getDeclaredMethods().length==0)throw new AssertionError();
  TransientBufferFix.release(11L,12L,13L,0L);
  TransientBufferFix.release(11L,12L,13L,14L);
  if(!"DUD".equals(org.lwjgl.util.vma.Vma.events.toString()))throw new AssertionError();
 }
}""")
    stub=out/'Vma.java'
    stub.write_text("""package org.lwjgl.util.vma;
public class Vma {
 public static final StringBuilder events=new StringBuilder();
 public static void vmaUnmapMemory(long a,long m){if(a!=11||m!=13)throw new AssertionError();events.append("U");}
 public static void vmaDestroyBuffer(long a,long b,long m){if(a!=11||b!=12||m!=13)throw new AssertionError();events.append("D");}
}""")
    fixture=out/'fixture'
    steps.append(run([JDK/'javac.exe','-cp',str(jar),'-d',fixture,stub,test],out,'compile-isolated-host-check'))
    steps.append(run([JDK/'java.exe','-Xverify:all','-cp',os.pathsep.join([str(fixture),str(jar),cp]),'Reference'],out,'define-real-class-and-check-map-balance'))
    report('transient254.json',dict(jar=bind(jar),baseline=old,sources=[bind(p) for p in [HERE/'TransientBufferFix.java',HERE/'PatchBootstrap.java',Path(__file__)]],commands=steps,physicalTested=False))


if __name__=='__main__':main()
