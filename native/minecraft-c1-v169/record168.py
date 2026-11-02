"""Promote only the strictly verified 1.68 tested scope, not game performance."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
 receipt=Path('D:/PS4-Java-Builds/c1-console-1.68/run-20261022T032953593943Z/receipt.json');r=json.loads(receipt.read_text())
 assert r['verdict']['suiteVerified'] is True and r['verdict']['errors']==[] and r['collectionErrors']==[]
 for row in r['files']:assert bind(row['path'])==row
 rows=r['validation'];timing=next(s for s in rows if s.get('probe')=='C1_paired_loop_timing');final=next(s for s in rows if s.get('probe')=='C1_expanded_summary')
 assert final['code']==0 and final['completedStages']==7
 phases=[s for s in rows if s.get('probe')=='C1_expanded_phase' and s.get('event')=='result']
 report=dict(schema=1,status='verified_expanded_C1_functionality_on_base_PS4_FW11',appVersion='1.68',runId=r['runId'],buildId=r['buildId'],packageSha256=r['packageSha256'],receipt=bind(receipt),expandedSuiteVerified=True,errors=[],verdict=r['verdict'],checks=sum(p['checks']for p in phases),checksAfterCompilation=sum(p['checksAfterCompilation']for p in phases),final=final,matchedLoop=timing,matchedLoopSpeedRatio=timing['interpretedNs']/timing['compiledNs'],heapMiB=64,codeCacheMiB=16,compileOnlyScope='org/ps4java/perf/C1Validation.compiled*',nativeFpeFix='Native BSD FPE_INTDIV=2/FPE_INTOVF=1; existing HotSpot metadata continuation retained',verifiedScope='15 actual C1 methods, numeric operations/conversions, Java exception recovery, objects/references, JNI calls, young/full GC, old-to-young barrier without intervening full-GC masking, compiled workers across GC, TLS identities and normal VM/shell shutdown',notVerified=['Minecraft C1 startup','unrestricted game/library compilation','1GiB heap C1 gameplay','world loading','Minecraft performance','C2 compiler','compiled polling-page fault branch'],consoleControlled=False)
 target=ROOT/'artifacts/c1-console-1.68-success-v1.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 doc=ROOT/'docs/native-hotspot-c1-1.68-outcome.md';assert not doc.exists()
 doc.write_text('''# C1 1.68: expanded functionality verified on base PS4, firmware 11.00

Run `1722488`, build `165da5a4-0415-4061-8f22-849ac3717243`, package SHA-256 `85db738b619dbf6dd6d93b255831e4e1b291e5374f7e4814542b089d35ae708c`.

The strict receiver accepted all seven phases with no evidence errors: 15 actual C1 methods, 1,069 checks (925 after C1 compilation), numeric conversions, nine exception cases, object/reference operations, native calls, actual young and full GC, an old-to-young barrier tested without full-GC masking, compiled workers across GC and correct native thread identities. The VM was destroyed cleanly and the application returned home. The native BSD divide-exception fix is exercised successfully.

Five rounds of the identical 65,536-iteration loop took **2.064562 ms C1** and **40.562089 ms interpreted** in the same x86 VM: **19.65 times for this workload**. It is not a Minecraft speedup. VM creation took 1.408894 seconds, expanded validation 0.331471 seconds, and destruction 0.000585 seconds.

This evidence covers the 64 MiB heap, 16 MiB code cache and filtered methods used by this test. It does not certify unrestricted compilation, the game's 1 GiB heap, Minecraft loading, world generation, FPS, C2 or the compiled polling-page fault branch. The next integration must measure those separately and retain the original working Zero game build.

Machine-readable outcome: `artifacts/c1-console-1.68-success-v1.json`. Original receipt and raw logs: `D:/PS4-Java-Builds/c1-console-1.68/run-20261022T032953593943Z/receipt.json`. No console remote control was used.
''',encoding='utf-8')
 print(target)
if __name__=='__main__':main()
