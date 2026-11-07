"""AliLauncher by AliHashemYT. Consolidated pre-package regression gate.

Actual production bodies execute on the host with explicit platform fixtures;
target compilation binds the genuine native kernel imports. No physical pass
is inferred. All game/account data is outside these synthetic fixture roots.
"""
import json, subprocess
from common import *

def main():
    out=output('alilauncher-mega251-regressions');steps=[]
    for label,path in [('native',HERE/'verify_native.py'),('files',HERE/'services/verify_files.py'),('runtime-recovery',HERE/'services/verify_runtime_recovery.py'),('runtime-installer',HERE/'services/verify_runtime_installer.py'),('ui',HERE/'verify_ui.py')]:
        steps.append(run(['python',path],out,'regress-'+label,timeout=600))
    steps.append(run(['python','-m','unittest','discover','-s',ROOT/'tests','-p','test_benchmark_cyrene_comparison.py'],out,'regress-benchmark-pairing',cwd=ROOT))
    base=json.loads(BASE.read_text(encoding='utf8'));jar=Path(base['observerJar']['path'])
    classes=out/'service-classes';sources=[p for p in sorted((HERE/'services').glob('*.java')) if not p.stem.endswith('Reference')]
    old=ROOT/'native/launcher-v231/services/ServicesReference.java';download=HERE/'services/DownloadRecoveryReference.java'
    steps.append(run([JDK/'javac.exe','-encoding','UTF-8','-source','17','-target','17','-XDstringConcat=inline','-cp',str(jar)+';'+str(xz_jar()),'-d',classes,*sources,old,download],out,'compile-inherited-services-and-download-regressions'))
    cp=str(classes)+';'+str(jar)+';'+str(xz_jar())
    steps.append(run([JDK/'java.exe','-Xverify:all','-Xmx256m','-cp',cp,'org.ps4java.services.ServicesReference',out/'service-fixture'],out,'execute-inherited-services-reference'))
    steps.append(run([JDK/'java.exe','-Xverify:all','-Xmx128m','-cp',cp,'org.ps4java.services.DownloadRecoveryReference',out/'download-fixture'],out,'execute-resumable-verified-download-reference'))
    receipts=[]
    for name in ['alilauncher-native251-reference-v1.json','alilauncher-file-manager251-reference-v1.json','alilauncher-runtime-recovery251-reference-v1.json','alilauncher-runtime-installer251-reference.json','alilauncher-ui251-reference-v1.json']:
        path=ROOT/'artifacts'/name;r=json.loads(path.read_text(encoding='utf8'))
        for row in r['sources']:assert bind(row['path'])==row,'Source changed during checks'
        receipts.append(bind(path))
    report('alilauncher-mega251-regressions-v1.json',dict(schema=1,status='all_available_PC_and_native_component_checks_passed_not_PS4',commands=steps,componentReceipts=receipts,
        sources=[*[bind(p) for p in sources],bind(old),bind(download),bind(__file__)],physicalPS4Tested=False,
        actualNativeImportsCompiled=True,worldsTouched=False,gameplayPerformanceMeasured=False))

if __name__=='__main__':main()
