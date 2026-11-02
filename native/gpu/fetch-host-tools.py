"""Install the pinned public Khronos host generators in an isolated cache."""
import hashlib,json,urllib.request,zipfile,shutil
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def binding(path):
    p=Path(path).resolve();return {'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def main():
    lock_path=HERE/'host-tools.lock.json';lock=json.loads(lock_path.read_text());out=Path('D:/PS4-Java-Builds/gpu-host-tools/glslang-16.6.0');out.mkdir(parents=True,exist_ok=True)
    archive=out/'glslang-16.6.0.zip'
    if not archive.exists():urllib.request.urlretrieve(lock['url'],archive)
    if binding(archive)['sha256']!=lock['sha256']:raise ValueError('Khronos host tool hash mismatch')
    license_path=out/'glslang-LICENSE.txt'
    if not license_path.exists():urllib.request.urlretrieve(lock['licenseUrl'],license_path)
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            name=PurePosixPath(entry.filename)
            if name.is_absolute() or '..' in name.parts or entry.external_attr>>16&0o170000==0o120000:raise ValueError('Unsafe host archive entry')
            z.extract(entry,out)
    compiler=next(out.rglob('glslang.exe'))
    # Mesa retains the older command name; this is the same verified binary.
    alias=compiler.with_name('glslangValidator.exe');shutil.copyfile(compiler,alias)
    binaries=[binding(path) for path in sorted(out.rglob('*.exe'))]
    report={'schema':1,'status':'verified_pinned_public_host_tools','lock':binding(lock_path),'directory':str(out),'archive':binding(archive),
        'license':binding(license_path),'binaries':binaries,'consoleTested':False,'gpuAccelerated':False,'hostToolsLinkedIntoPS4':False}
    target=ROOT/'artifacts/gpu-host-tools.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'report':str(target),'executables':[Path(row['path']).name for row in binaries]}))
if __name__=='__main__':main()
