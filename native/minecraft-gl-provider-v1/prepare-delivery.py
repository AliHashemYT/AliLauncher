"""Derive160 gates with exact inherited algorithms and a bounded link/JAR delta."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 old=ROOT/'native/gpu/window-delivery-v159';new=ROOT/'native/gpu/window-delivery-v160';new.mkdir()
 fast=ROOT/'native/gpu/elf-fast-v160';fast.mkdir();(fast/'elf_fast.py').write_text((ROOT/'native/gpu/elf-fast-v159/elf_fast.py').read_text().replace('1.59','1.60'))
 def adapt(n):return (old/n).read_text().replace('1.59','1.60').replace('v159','v160')
 t=adapt('package.py');t=edit(t,'require, binding = base.require, base.binding',"MINECRAFT_FIELDS += ('glProviderHostReference','glProviderPreviousSession','glProviderPreviousBlocked','glProviderSource','glProviderSourcePatches')\nrequire, binding = base.require, base.binding")
 # Correct the inherited notice's scope for the actual complete-game candidate.
 t=t.replace('This candidate retains the successful1.21 GPU/OpenAL fixtures and adds Java STB PNG decode,', 'This candidate attempts the original signed Minecraft1.20.1 demo after all prior probes. It adds an explicit real GLFW OpenGL function provider before Main, retaining certificate validation and existing native repairs. Hardware title/gameplay remains unverified. Historical baseline: the1.21 GPU/OpenAL fixtures added Java STB PNG decode,')
 (new/'package.py').write_text(t)
 for n in ('record.py','test-reader.py','test-filenames.py'):(new/n).write_text(adapt(n))
 freezer=(old/'freeze_158.py').read_text().replace('Reuse hash-verified immutable1.58 copies; freeze every new1.59 input.','Reuse hash-verified immutable1.59 copies; freeze every new1.60 input.').replace('gpu-window-delivery-1.58.json','gpu-window-delivery-1.59.json').replace("prior['appVersion']=='1.58'","prior['appVersion']=='1.59'")
 (new/'freeze_159.py').write_text(freezer)
 t=adapt('stage.py').replace('Validating159','Validating160').replace('Freezing159','Freezing160').replace('game159_immutable_copies','game160_immutable_copies')
 t=edit(t,"host=evidence('minecraft-real-launch-reference-v4.json')","host=evidence('minecraft-real-launch-reference-v5.json')")
 t=edit(t,"previous=evidence('gpu-java-window-build-1.58.json')","previous=evidence('gpu-java-window-build-1.59.json')")
 t=edit(t,"oldpackage=evidence('gpu-java-package-1.58.json')","oldpackage=evidence('gpu-java-package-1.59.json')")
 t=edit(t,"    addition=[session['callbackScopeObject']['path'],'--wrap=ps4java_gpu_window_probe']\n    expected[expected.index(session['activeJvmArchive']['path']):expected.index(session['activeJvmArchive']['path'])]=addition", "    replaced[previous['minecraftLaunchObject']['path']]=session['minecraftLaunchObject']['path']\n    expected=[replaced.get(part,part) for part in oldlink]\n    require(previous['callbackScopeObject']==session['callbackScopeObject'],'Callback repair object changed')")
 t=edit(t,"ROOT/'docs/native-minecraft-callback-1.60-build.md'","ROOT/'docs/native-minecraft-gl-provider-1.60-build.md'")
 start=t.index("    oldfreezer=ROOT/'native/gpu/window-delivery-v158/freeze_157.py'");end=t.index("    reuse=evidence('gpu-freeze-reference-1.54-ancestor153.json')",start)
 replacement='''    oldfreezer=ROOT/'native/gpu/window-delivery-v159/freeze_158.py';newfreezer=HERE/'freeze_159.py'
    expected=oldfreezer.read_text().replace('Reuse hash-verified immutable1.58 copies; freeze every new1.59 input.','Reuse hash-verified immutable1.59 copies; freeze every new1.60 input.').replace('gpu-window-delivery-1.58.json','gpu-window-delivery-1.59.json').replace("prior['appVersion']=='1.58'","prior['appVersion']=='1.59'")
    require(newfreezer.read_text()==expected,'Preservation implementation changed beyond selected ancestor')
'''
 t=t[:start]+replacement+t[end:];t=t.replace("HERE/'freeze_158.py'","HERE/'freeze_159.py'")
 marker="    for data in (native,nr,java,jni,blocked,callback,crash158):"
 extra="    blocked159=evidence('minecraft-console-1.59-blocked.json')\n    require(blocked159['nativeCallbackScopeVerified'] and blocked159['preflightFiles']==48 and blocked159['gameJvmExitCode']==-1,'159 actual game blocker differs')\n    require(session['glProviderHostReference']==binding(ROOT/'artifacts/minecraft-real-launch-reference-v5.json') and host['source']==session['glProviderSource'],'GL provider bridge/source mismatch')\n    require('REAL_MINECRAFT real_glfw_opengl_provider_installed' in Path(host['gameLog']['path']).read_text(),'Host did not execute explicit provider path')\n"
 t=edit(t,marker,extra+marker)
 (new/'stage.py').write_text(t)
 t=(ROOT/'native/minecraft-callback-v1/test-linked.py').read_text().replace('1.59','1.60').replace('v159','v160')
 t=t.replace("previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.58.json').read_text())","previous157=json.loads((ROOT/'artifacts/gpu-java-window-build-1.59.json').read_text())")
 # Prior Java test payloads and VM are preserved; the game bridge is intentionally replaced.
 t=t.replace('javaPayloadsUnchangedFrom156=True,','priorJavaTestPayloadsPreserved=True,gameBridgeChanged=True,')
 (HERE/'test-linked.py').write_text(t)
 print(str(new))
if __name__=='__main__':main()
