"""AliLauncher by AliHashemYT. Genuine JNI realpath and source-built ZIPFS.

The metadata boundary of the native resolver is injected on the host. ZIPFS
then reads authentic local archives through Windows I/O, not PS4 syscalls.
"""
import json,os,re,shutil,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *

def main():
    out=output('minecraft263-host239');commands=[]
    def checked(c,label):
        r=run(c,out,label,240);commands.append(r);assert not r['exitCode'],r['log']['path'];return Path(r['log']['path']).read_text(encoding='utf8')
    image=json.loads((ROOT/'artifacts/java25-source-image-v12.json').read_text(encoding='utf8'));headers=Path(image['directory'])/'native-headers'
    header=(headers/'sun_nio_fs_UnixNativeDispatcher.h').read_text(encoding='utf8');assert re.search(r'Method:\s*realpath0\s*\* Signature:\s*\(J\)\[B',header)
    flags=['-std=c++17','-O2','-g','-I',JDK.parent/'include','-I',JDK.parent/'include/win32','-I',headers,'-I',ROOT/'native/nio-realpath-v1']
    objects=[]
    for name in ['realpath','realpath_jni','reference_fixture']:
        p=ROOT/'native/nio-realpath-v1'/(name+'.cpp');obj=out/(name+'.o');checked([LLVM/'clang++.exe',*flags,'-c',p,'-o',obj],'compile-realpath-'+name);objects.append(obj)
    exe=out/'realpath-reference.exe';checked([LLVM/'clang++.exe','-static',*objects,'-o',exe],'link-genuine-realpath-JNI-reference')
    patch=out/'patch-java-base'
    for name in ['UnixFileAttributes','UnixFileKey','UnixException']:
        source=Path(image['directory'])/'classes/java.base/sun/nio/fs'/(name+'.class');dest=patch/'sun/nio/fs'/source.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
    text=checked([exe,JDK.parent/'bin/server/jvm.dll',patch,out],'execute-checked-realpath-and-real-Java25-JNI');m=re.search(r'NIO_REALPATH_REFERENCE_PASS native=(\d+) total=(\d+) create=0 destroy=0',text);assert m,text[-1000:]
    content=json.loads((ROOT/'artifacts/minecraft263-content-v1.json').read_text(encoding='utf8'))
    archives=[r['file'] for r in content['files'] if r['kind'] in ['client','library']]
    game=json.loads((ROOT/'artifacts/minecraft263-game-build-v238.json').read_text(encoding='utf8'));archives += [r['file'] for r in game['packaged']]
    archives=list({r['path']:r for r in archives}.values())
    for row in archives:assert bind(row['path'])==row
    image2=json.loads((ROOT/'artifacts/java25-game-modules-v2.json').read_text(encoding='utf8'))
    # This path is the source-built BSD module, not copied host JDK classes.
    module=next(r for r in image2['moduleRows'] if r['name']=='jdk.zipfs')
    for row in module['classes']:assert bind(row['path'])==row
    zipfs=Path(next(r['path'] for r in module['classes'] if Path(r['path']).name=='ZipFileSystem.class')).parents[3]
    assert (zipfs/'jdk/nio/zipfs/ZipFileSystem.class').is_file()
    classes=out/'classes';checked([JDK/'javac.exe','--release','25','-d',classes,HERE/'game239/ZipResources239Reference.java'],'compile-archive-resource-reference')
    args=out/'archive-paths.txt';args.write_text('\n'.join(r['path'] for r in archives)+'\n',encoding='utf8')
    text=checked([JDK/'java.exe','--patch-module=jdk.zipfs='+str(zipfs),'--add-modules=jdk.zipfs','-cp',classes,'ZipResources239Reference',args],'read-authentic-client-and-library-resources-with-source-built-ZIPFS')
    q=re.search(r'ZIP_RESOURCES239_PASSED archives=(\d+) shaders=(\d+) shaderBytes=(\d+) missingArchiveRejected=true',text);assert q and int(q[1])==len(archives) and int(q[2])>0
    for row in archives:assert bind(row['path'])==row
    report('minecraft263-host-checks-v239.json',dict(schema=1,status='host_realpath_JNI_and_source_ZIPFS_passed_not_PS4_acceptance',outputDirectory=str(out),commands=commands,realpathNativeChecks=int(m[1]),realpathTotalChecks=int(m[2]),actualJava25JniByteArrays=True,metadataBoundaryInjected=True,symlinksRejectedRatherThanFollowed=True,sourceBuiltBsdZipfs=True,zipfsClassesDirectory=str(zipfs),archivesRead=len(archives),shaderFilesRead=int(q[2]),shaderBytesRead=int(q[3]),archiveHashesUnchanged=True,missingArchiveRejected=True,actualWindowsFilesystemUsedForArchiveReads=True,physicalPs4Tested=False,ps4MinecraftTitleVerified=False))
if __name__=='__main__':main()
