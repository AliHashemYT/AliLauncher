"""Check a reviewed ZIP path's known Unix dispatcher dependencies, not all call graphs."""
from pathlib import Path
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'.deps/openjdk17-bsd'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def main():
    target=ROOT/'artifacts/zipfs-known-native-closure-v1.json';assert not target.exists()
    snippets={
      'src/jdk.zipfs/share/classes/jdk/nio/zipfs/ZipFileSystemProvider.java':['realPath = path.toRealPath();','tempPath::toRealPath'],
      'src/jdk.zipfs/share/classes/jdk/nio/zipfs/ZipFileSystem.java':['Files.delete(zfpath);','Files.setPosixFilePermissions(tmpFile, attrs.permissions());','Files.move(tmpFile, zfpath, REPLACE_EXISTING);'],
      'src/java.base/unix/classes/sun/nio/fs/UnixPath.java':['byte[] rp = realpath(absolute);'],
      'src/java.base/unix/classes/sun/nio/fs/UnixCopyFile.java':['sourceAttrs = UnixFileAttributes.get(source, false);','rename(source, target);'],
      'src/java.base/unix/classes/sun/nio/fs/UnixNativeDispatcher.java':['private static native byte[] realpath0(long pathAddress)']}
    sources=[]
    for relative,anchors in snippets.items():
        p=SRC/relative;data=p.read_bytes().replace(b'\r\n',b'\n')
        blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        expected=subprocess.check_output(['git','-c','safe.directory='+str(SRC),'-C',str(SRC),'rev-parse',PIN+':'+relative],text=True).strip();assert blob==expected
        text=p.read_text();assert all(anchor in text for anchor in anchors)
        sources.append(dict(file=binding(p),gitBlob=blob,reviewedAnchors=anchors))
    # Some retained entries (e.g. getcwd) have deliberately limited behavior.
    # Presence is necessary, not proof that every function supports all options.
    names=['access0','chmod0','close0','closedir','exists0','getcwd','init','lstat0','mkdir0','open0','opendir0','read','readdir','realpath0','rename0','rmdir0','stat0','stat1','strerror','unlink0','write']
    required={'Java_sun_nio_fs_UnixNativeDispatcher_'+name for name in names};versions={}
    for version in ('1.42','1.43','1.44'):
        p=ROOT/'artifacts'/('gpu-java-window-build-'+version+'.json');s=json.loads(p.read_text());a=json.loads(Path(s['actualAudioRuntimeBuild']['path']).read_text())
        table=Path(a['tableSource']['path']);assert binding(table)==a['tableSource'];defined=set(re.findall(r'\{"([^\"]+)"',table.read_text()))
        versions[version]=dict(session=binding(p),registrySource=binding(table),entries=len(defined),missing=sorted(required-defined))
    assert len(versions['1.42']['missing'])==7 and versions['1.43']['missing']==['Java_sun_nio_fs_UnixNativeDispatcher_realpath0'] and versions['1.44']['missing']==[]
    value=dict(schema=1,status='reviewed_zip_uri_path_known_native_bindings_present',sourceCommit=PIN,source=binding(__file__),reviewedSources=sources,
        knownRequiredUnixMethods=sorted(required),versions=versions,exhaustiveCallGraph=False,targetBehaviorVerified=False,
        symlinkResolutionSupported=False,relativeNativeRealpathSupported=False,consoleTested=False,nativePlay=False,
        scope='Pinned-source anchors and reviewed Unix dispatcher name subset for the default ZIP URI create/sync/reopen path and fixture cleanup. This caught realpath0 before1.43 upload. It is not exhaustive Java/native closure, semantic equivalence, complete POSIX realpath or a successful target ZIP test.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],knownMethods=len(required),report=str(target))))
if __name__=='__main__':main()
