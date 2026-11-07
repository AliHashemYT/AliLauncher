"""AliLauncher — created and maintained by AliHashemYT. Manual file manager and guided USB host/Java17 sparse-image checks."""
from pathlib import Path
from datetime import datetime, timezone
import os,json,subprocess,hashlib,uuid
import sys

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
sys.path.insert(0,str(ROOT/'native/runtime-next251'))
from dependencies import xz_jar,LOCK as RUNTIME_LOCK

def bind(path):
    p=Path(path).resolve()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())

def main():
    out=Path('G:/OrbisCraft-Builds/file-manager251')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    base=Path('G:/OrbisCraft-Builds/dev234/build-001/build.json')
    receipt=json.loads(base.read_text(encoding='utf-8'));jar=Path(receipt['observerJar']['path'])
    assert bind(jar)==receipt['observerJar']
    env=dict(os.environ)
    for key in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(key,None)
    steps=[]
    def run(args,label):
        args=list(map(str,args));p=subprocess.run(args,cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240)
        log=out/(label+'.log');log.write_bytes((p.stdout+p.stderr).encode('utf-8'));steps.append(dict(command=args,exitCode=p.returncode,log=bind(log)))
        print(label,p.returncode,flush=True)
        if p.returncode:print(p.stdout+p.stderr);raise SystemExit(p.returncode)
        return p.stdout
    sources=[HERE/name for name in ['LauncherServicesWorker.java','UsbContent.java','FileManager.java','NativeUsb.java','RuntimeCatalog.java','CrashPreview.java','NativeRuntimeInstaller.java','SafeRuntimeTar.java']]
    host=out/'host';native=out/'native';test=HERE/'FileManagerReference.java'
    run([JDK/'javac.exe','-cp',str(jar)+';'+str(xz_jar()),'-d',host,*sources,test,HERE/'UsbReference.java',HERE/'NativeUsbReference.java'],'compile-host')
    (host/'org/ps4java/services/native-runtimes.json').write_bytes(RUNTIME_LOCK.read_bytes())
    nativeProjection=run([JDK/'java.exe','-Xverify:all','-cp',str(host)+';'+str(jar),'org.ps4java.services.NativeUsbReference'],'native-usb-projection-reference')
    result=run([JDK/'java.exe','-Xverify:all','-Xmx256m','-cp',str(host)+';'+str(jar),'org.ps4java.services.FileManagerReference',out/'fixtures'],'file-manager-security-reference')
    summary=json.loads(result.strip().splitlines()[-1]);assert summary['status']=='PC_REFERENCE_PASSED_NOT_PS4'
    guided=run([JDK/'java.exe','-Xverify:all','-Xmx256m','-cp',str(host)+';'+str(jar),'org.ps4java.services.UsbReference',out/'guided-fixtures'],'guided-usb-security-reference')
    guidedSummary=json.loads(guided.strip().splitlines()[-1]);assert guidedSummary['status']=='PC_REFERENCE_PASSED_NOT_PS4'
    image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text(encoding='utf-8'))
    run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','-cp',str(jar)+';'+str(xz_jar()),'-XDstringConcat=inline','-d',native,*sources],'compile-actual-sparse-java17-image')
    data=dict(schema=1,status='PC_REFERENCE_PASSED_NOT_PS4',consoleTested=False,existingConsoleDataTouched=False,networkUsed=False,baselineJar=bind(jar),baselineReceipt=bind(base),sources=[bind(p)for p in sources+[test,HERE/'UsbReference.java',HERE/'NativeUsbReference.java',Path(__file__)]],outputDirectory=str(out),classes=str(native),summary=summary,guidedSummary=guidedSummary,commands=steps,limitations=['Host filesystem tests do not prove PS4 USB mounts, input, I/O throughput or console JNI support.','Manual file manager copies arbitrary regular files without interpreting compatibility; guided mod imports remain separately validated.','Manual file copying never opens or converts worlds. Guided world import additionally validates DataVersion; the user must not open a mismatched-version world.','Current upstream mrpack installer remains limited to 1.20.1 Fabric.','Forced process termination can leave a partial set of completed multi-item copies; staged files remain separate and overwrite backups remain recoverable. Normal exception/cancel paths roll back.'])
    target=ROOT/'artifacts/alilauncher-file-manager251-reference-v1.json';target.write_bytes((json.dumps(data,indent=2)+'\n').encode('utf-8'));print(target)

if __name__=='__main__':main()
