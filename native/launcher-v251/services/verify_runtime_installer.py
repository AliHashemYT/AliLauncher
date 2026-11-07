"""AliLauncher by AliHashemYT. Execute archive installation and hostile tar tests."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *

def main():
    out=output('native-runtime-installer251');steps=[];services=HERE/'services'
    base=json.loads(BASE.read_text());jar=base['observerJar']['path'];classes=out/'classes'
    sources=[services/n for n in ['NativeRuntimeInstaller.java','SafeRuntimeTar.java','RuntimeCatalog.java','RuntimeInstallerReference.java']]
    cp=jar+';'+str(xz_jar())
    steps.append(run([JDK/'javac.exe','--release','17','-encoding','UTF-8','-cp',cp,'-d',classes,*sources],out,'compile-native-runtime-installer-and-security-fixtures'))
    (classes/'org/ps4java/services/native-runtimes.json').write_bytes(RUNTIME_LOCK.read_bytes())
    versions=[]
    for expected in json.loads(RUNTIME_LOCK.read_text())['artifacts']:
        archive=Path('G:/OrbisCraft-Builds/cyrene-native-runtime-assets')/('jre'+str(expected['version'])+'-orbis-x86_64.tar.xz');assert bind(archive)['sha256']==expected['sha256']
        steps.append(run([JDK/'java.exe','-Xverify:all','-Xmx256m','-cp',str(classes)+';'+cp,'org.ps4java.services.RuntimeInstallerReference',out/('fixtures-'+expected['id']),archive,expected['id']],out,'execute-real-'+expected['id']+'-archive-security-and-repair',300))
        summary=json.loads(Path(steps[-1]['log']['path']).read_text().splitlines()[-1]);assert summary['realPinnedNativeArchiveInstalled'] and not summary['runtimeActivated'];versions.append(summary)
    summary=dict(status='PC_NATIVE_ARCHIVE_INSTALL_PASSED_NOT_PS4',versions=versions,checks=sum(r['checks']for r in versions),runtimeActivated=False)
    report('alilauncher-runtime-installer251-reference.json',dict(schema=1,status=summary['status'],summary=summary,commands=steps,sources=[*[bind(p)for p in sources],bind(RUNTIME_LOCK),bind(__file__)],decoder=bind(xz_jar()),physicalPS4Tested=False))
if __name__=='__main__':main()
