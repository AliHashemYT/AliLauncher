"""Additive namespace-aware Fabric adapter over the frozen1.85 Java source snapshot.
Root build invokes adapt(sourceName, text) before compilation. No native/game source is rewritten.
The caller must add official Fabric deps + the ported loader and FabricBoot/FabricNames sources."""
from pathlib import Path
import re
def reflection(text):
 # These helper sources use variables/receiver.getClass(), not arbitrary expressions.
 for original,next_ in [("getMethod","getMethod"),("getField","getField"),("getDeclaredField","getDeclaredField")]:
  pattern=r"(\b[A-Za-z_][A-Za-z0-9_]*(?:\.getClass\(\))?)\."+original+r"\("
  text=re.sub(pattern,lambda m:"FabricNames."+next_+"("+m[1]+",",text)
 # Reflective class constants known to be official obfuscated game names.
 text=re.sub(r'Class\.forName\("([a-z]{1,4})",',r'Class.forName(FabricNames.className("\1"),',text)
 text=re.sub(r'Class\.forName\("([a-z]{1,4})"\)',r'Class.forName(FabricNames.className("\1"))',text)
 text=re.sub(r'(\b[A-Za-z_][A-Za-z0-9_]*)\.getClass\(\)\.getName\(\)',r'FabricNames.name(\1)',text)
 return text
def adapt(name,text):
 if name in ["RealMinecraftStart.java","WorldPerformanceObserver.java","PaletteCodecCache.java"]:text=reflection(text)
 if name=="PaletteCodecCache.java":text=text.replace("package org.ps4java.game;","package org.ps4java.game;\nimport org.ps4java.launch.FabricNames;")
 if name=="GameplayPatches.java":
  text=text.replace('((Enum<?>)value).getDeclaringClass().getName().equals("eng")','FabricNames.officialName(((Enum<?>)value).getDeclaringClass().getName()).equals("eng")')
 if name=="TransitionHooks.java":text=text.replace("screen.getClass().getName()","FabricNames.name(screen)")
 if name=="WorldPerformanceObserver.java":
  text=text.replace('frame.getClassName().equals("enn")&&frame.getMethodName().equals("f")','frame.getClassName().equals(FabricNames.className("enn"))&&frame.getMethodName().equals(FabricNames.methodName("enn","f","(Z)V"))')
 if name!="RealMinecraftStart.java":return text
 # Parent may add account launch argument selection separately; this recipe preserves the original
 # demo arguments verbatim and does not manufacture an entitlement or remove --demo.
 pattern=r'            String\[\] arguments = \{.*? "--disableChat" \};'
 found=re.search(pattern,text,re.S)
 if found is None:raise AssertionError("Expected original argument builder before account integration")
 arguments=found[0];text=text[:found.start()]+text[found.end():]
 resource='try (PrintStream output = new PrintStream(InstanceSelection.output(log,game), true, StandardCharsets.UTF_8);\n             URLClassLoader loader = ChunkProfileLoader.create(urls, RealMinecraftStart.class.getClassLoader())) {'
 assert text.count(resource)==1
 text=text.replace(resource,'try (PrintStream output = new PrintStream(InstanceSelection.output(log,game), true, StandardCharsets.UTF_8)) {')
 insertion='''            boolean fabric = "fabric".equals(System.getProperty("ps4java.instance.loader","vanilla"));
            URLClassLoader vanilla = fabric ? null : ChunkProfileLoader.create(urls,RealMinecraftStart.class.getClassLoader());
            ClassLoader loader = fabric ? org.ps4java.fabric.FabricBoot.prepareAndInitialize(urls,
                Path.of(required(p,"fabric.client")),required(p,"fabric.client.sha256"),arguments) : vanilla;
            try(AutoCloseable session = vanilla == null ? () -> {} : vanilla) {
'''
 needle='            System.setOut(output); System.setErr(output);';assert text.count(needle)==1
 text=text.replace(needle,needle+'\n'+arguments+'\n'+insertion)
 old='''                Class<?> main = Class.forName("net.minecraft.client.main.Main", true, loader);
                if (main.getClassLoader() != loader) throw new SecurityException("Client loader shadowed");
                event("official_main_invoked_demo_no_credentials", 2);
                FabricNames.getMethod(main,"main", String[].class).invoke(null, (Object) arguments);'''
 assert text.count(old)==1
 text=text.replace(old,'''                if(fabric){event("genuine_Fabric_Knot_client_invoked",2);org.ps4java.fabric.FabricBoot.launch(loader);}
                else {
                    Class<?> main=Class.forName("net.minecraft.client.main.Main",true,loader);
                    if(main.getClassLoader()!=loader)throw new SecurityException("Client loader shadowed");
                    event("official_main_invoked_demo_no_credentials",2);
                    FabricNames.getMethod(main,"main",String[].class).invoke(null,(Object)arguments);
                }''')
 needle='        } finally {\n            Thread.currentThread().setContextClassLoader(savedLoader);';assert text.count(needle)==1
 text=text.replace(needle,'            }\n'+needle)
 # Observer compares title names; frame reflection adapter maps methods/fields, classifiers map names.
 text=text.replace('String name = current == null ? "none" : current.getClass().getName();','String name = current == null ? "none" : FabricNames.name(current);')
 return text
if __name__=="__main__":
 import json
 root=Path(__file__).resolve().parents[3];base=json.loads((root/"artifacts/native-launcher-build-1.85-v4.json").read_text())
 output=Path(__file__).parent/"generated";output.mkdir(exist_ok=True)
 for row in base["javaSources"]:
  p=Path(row["path"]);value=adapt(p.name,p.read_text());(output/p.name).write_text(value)
 print(output)
