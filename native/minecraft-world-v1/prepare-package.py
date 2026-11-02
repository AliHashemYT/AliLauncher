"""Adapt the proven package algorithm to the exact final163 world-I/O receipt."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
old=ROOT/'native/gpu/window-delivery-v162';new=ROOT/'native/gpu/window-delivery-v163';assert not new.exists();new.mkdir()
fast=ROOT/'native/gpu/elf-fast-v163';assert not fast.exists();fast.mkdir();(fast/'elf_fast.py').write_text((ROOT/'native/gpu/elf-fast-v162/elf_fast.py').read_text().replace('1.62','1.63'))
t=(old/'package.py').read_text().replace('1.62','1.63').replace('v162','v163').replace('4431','4433')
t=t.replace("self.read_report('gpu-java-window-build-1.63.json')","self.read_report('gpu-java-window-build-1.63-worldio.json')")
t=t.replace("actual['baselineBindingsPreserved']==4425","actual['baselineBindingsPreserved']==4431")
t=t.replace("session['preservedJvmArchive']==actual['hotspotArchive']","session['activeJvmArchive']==actual['hotspotArchive']")
fields=('worldImageBuild','worldVmBuild','worldJavaReference','worldHostReference','worldReloadReference','worldBlockedEvidence','cursorReference','profilerReference','permissionReference','worldAddedObjects','worldSourcePatches','cursorVisibleCandidate','profileCpuWallCalls','executionPermissionCandidateOnly','generatedCodeExecuted','jitEnabled','performanceImprovementMeasured','vmPreservedMembers','vmChangedMembers','priorRegistryRowsPreserved','previousRuntimePayloadsPreserved','changedRuntimePayloads','worldIoNativeBuild','worldIoNativeReference','worldIoJavaReference','worldIoSessionSource','worldIoSessionObject','worldIoObject','worldIoTableSource','worldIoTableObject','worldIoPayloads','worldIoExpectedChecks','worldIoPreviousDraft','worldIoSourcePatches','addedRegistryRows','addedRuntimePayloads')
anchor='require, binding = base.require, base.binding';assert t.count(anchor)==1;t=t.replace(anchor,'MINECRAFT_FIELDS += '+repr(fields)+'\n'+anchor)
anchor="        files.update(self.session['durabilityPayloads'])";assert t.count(anchor)==1;t=t.replace(anchor,anchor+"\n        require(not set(files)&set(self.session['worldIoPayloads']),'World storage payload overlap')\n        files.update(self.session['worldIoPayloads'])")
t=t.replace("for folder in ('native/minecraft-interactive-v1'","for folder in ('native/minecraft-world-v1','native/minecraft-interactive-v1'")
anchor="        self.stage_text('notices/Java-GPU-probe-1.63.txt',";assert t.count(anchor)==1;t=t.replace(anchor,anchor+"\n            'World-entry163: pinned image/type batch, checked unavailable optional server-icon ImageIO codec, pwrite/readv native closure and57-check storage probe. Application pointer and measured native-call timing. Successful GNM boolean traces sampled, normal gameplay logs avoid per-submit fsync, driver/class verbosity reduced. Same Zero interpreter source compiled O3; no JIT or measured target FPS improvement claimed. Original signed demo/auth restrictions preserved.\\n\\n'")
(new/'package.py').write_text(t)
print(str(new/'package.py'))
