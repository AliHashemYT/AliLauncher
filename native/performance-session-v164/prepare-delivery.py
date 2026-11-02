"""Adapt packaging identity and explicitly add164 deltas; retain crypto algorithms."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OLD=ROOT/'native/gpu/window-delivery-v163';NEW=ROOT/'native/gpu/window-delivery-v164'
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def write(name,t):p=NEW/name;assert not p.exists();p.parent.mkdir(exist_ok=True);p.write_text(t);print(p)
def main():
 t=(OLD/'package-v2.py').read_text().replace('1.63','1.64').replace('v163','v164').replace('gpu-java-package-1.64-v2.json','gpu-java-package-1.64.json')
 t=t.replace("ROOT/'native/gpu/elf-fast-v164/elf_fast.py'","ROOT/'native/gpu/elf-fast-v163/elf_fast.py'")
 t=edit(t,"self.read_report('gpu-java-window-build-1.64-safe.json')","self.read_report('gpu-java-window-build-1.64.json')")
 fields=('worldDiagnosticLoadingSeconds','worldDiagnosticLoadedSampleSeconds','worldDiagnosticNativeTitleLimitSeconds','worldDiagnosticNativeWorldLimitSeconds','worldDiagnosticIsolatedProfile','worldDiagnosticRemoteConfig','worldDiagnosticGameDir','worldDiagnosticPregenDelivery','worldDiagnosticObserverReference','worldDiagnosticProcessorCap','worldDiagnosticNativeCpuBuild','worldDiagnosticJitProof','worldDiagnosticBitsReference','worldDiagnosticArithmeticReference','worldDiagnosticSourcePatches','worldDiagnosticNewObjects','worldDiagnosticPayloads','worldDiagnosticBridge')
 t=edit(t,'require, binding = base.require, base.binding','MINECRAFT_FIELDS += '+repr(fields)+'\nrequire, binding = base.require, base.binding')
 anchor="for folder in ('native/minecraft-world-v1',";t=edit(t,anchor,"for folder in ('native/performance-session-v164','native/native-performance-v164','native/world-performance-v1','native/jit-performance-v1','native/pregen-world-v1','native/performance-evidence-v164','native/minecraft-world-v1',")
 start=t.index("        self.stage_text('notices/Java-GPU-probe-1.64.txt',");end=t.index('\n    def metadata_fields(self):',start)
 t=t[:start]+"        self.stage_copy(ROOT/'docs/native-minecraft-world-1.64-build.md','notices/Java-GPU-probe-1.64.txt')\n"+t[end:]
 write('package.py',t)
 t=(OLD/'stage.py').read_text().replace('1.63','1.64').replace('v163','v164').replace('gpu-java-package-1.64-v2.json','gpu-java-package-1.64.json').replace("HERE/'package-v2.py'","HERE/'package.py'").replace("HERE/'freeze_162.py'","HERE/'freeze_163.py'")
 t=edit(t,'require(len(runtime_targets)==66','require(len(runtime_targets)==69');t=t.replace('Exact sixty-six Java runtime payloads required','Exact sixty-nine Java runtime payloads required')
 t=edit(t,'for path in (Path(__file__),HERE/\'record.py\',ROOT/\'docs/native-minecraft-world-1.64-build.md\'):',"for path in (Path(__file__),HERE/'record.py',ROOT/'docs/native-minecraft-world-1.64-build.md'):")
 t=t.replace('telemetry\\.jsonl)','telemetry\\.jsonl|cpu-benchmarks\\.jsonl|diagnostic-recovery\\.json)')
 write('stage.py',t)
 t=(OLD/'freeze_162.py').read_text().replace('Reuse hash-verified immutable1.62 copies; freeze every new1.63 input.','Reuse hash-verified immutable1.63 copies; freeze every new1.64 input.').replace('gpu-window-delivery-1.62.json','gpu-window-delivery-1.63.json').replace("prior['appVersion']=='1.62'","prior['appVersion']=='1.63'")
 write('freeze_163.py',t)
if __name__=='__main__':main()
