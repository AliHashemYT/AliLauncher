"""Build six pinned-signature filesystem adapters and a private libc selection."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, importlib.util, json, os, re, shutil, subprocess
ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).parent
SDK=ROOT/'.deps/openorbis-0.5.4'; SRC=ROOT/'.deps/openjdk17-bsd'
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'; JDK=ROOT/'.deps/jdk-17.0.16+8'
PIN='4393b4c31a406bdf46aea1c092c1828846a5b962'
METHODS={'mkdir0':'(JI)V','rmdir0':'(J)V','unlink0':'(J)V','rename0':'(JJ)V',
         'chmod0':'(JI)V','lstat0':'(JLsun/nio/fs/UnixFileAttributes;)V'}
def binding(p):
    p=Path(p).resolve()
    with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),bytes=p.stat().st_size,sha256=digest)
def members(path):
    """Hash member payloads in order, including duplicate-name occurrences."""
    raw=Path(path).read_bytes();assert raw[:8]==b'!<arch>\n'
    offset=8;names=b'';rows=[]
    while offset<len(raw):
        head=raw[offset:offset+60];assert len(head)==60 and head[58:60]==b'`\n'
        size=int(head[48:58]);body=raw[offset+60:offset+60+size];assert len(body)==size
        offset+=60+size+(size&1);label=head[:16].decode('ascii').strip()
        if label=='//':names=body;continue
        if label in ('/','/SYM64/'):continue
        if label.startswith('/'):
            start=int(label[1:]);name=names[start:names.index(b'/\n',start)].decode()
        else:name=label.rstrip('/')
        rows.append(dict(name=name,bytes=len(body),sha256=hashlib.sha256(body).hexdigest()))
    assert offset==len(raw)
    return rows
def main():
    target=ROOT/'artifacts/nio-mutation-build-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/nio-mutation-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    inputs={};commands=[]
    def bind(p,row=None):
        value=binding(p)
        if row:assert value['path']==row['path'] and value['sha256']==row['sha256'] and ('bytes' not in row or value['bytes']==row['bytes']),str(p)
        if value['path'] in inputs:assert inputs[value['path']]==value
        inputs[value['path']]=value;return value
    env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
    def run(c,n):
        c=list(map(str,c));bind(c[0]);p=subprocess.run(c,capture_output=True,text=True,errors='replace',env=env,timeout=180)
        log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)))
        assert p.returncode==0,str(log);return p.stdout
    bind(__file__);meta_path=ROOT/'artifacts/libnio-metadata-build.json';bind(meta_path);meta=json.loads(meta_path.read_text())
    assert meta['sourceCommit']==PIN
    declaration=meta['javaSourceDeclaration'];bind(declaration['path'],declaration)
    raw=Path(declaration['path']).read_bytes().replace(b'\r\n',b'\n')
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==declaration['gitBlob']
    # Declaration records also contain Git provenance, so compare byte bindings explicitly.
    header=meta['generatedHeader'];bind(header['path'],header)
    inventory=[dict(method=n,descriptor=d,returnType=t,symbol=s,arguments=a.strip())
        for n,d,t,s,a in re.findall(r'Method:\s*(\S+)\s*\* Signature:\s*(\S+)\s*\*/\s*JNIEXPORT\s+(\w+)\s+JNICALL\s+(\w+)\s*\(([^;]+)\);',Path(header['path']).read_text()) if n in METHODS]
    assert {r['method']:r['descriptor'] for r in inventory}==METHODS
    upstream=SRC/'src/java.base/unix/native/libnio/fs/UnixNativeDispatcher.c';bind(upstream)
    expected=subprocess.check_output(['git','-c','safe.directory='+str(SRC),'-C',str(SRC),'rev-parse',PIN+':'+upstream.relative_to(SRC).as_posix()],text=True).strip()
    raw=upstream.read_bytes().replace(b'\r\n',b'\n');assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected
    flags=['--target=x86_64-pc-freebsd12-elf','-std=c++17','-O2','-g','-fPIC','-ffunction-sections','-fdata-sections','-fno-stack-protector',
        '-D__ORBIS__=1','-D_GNU_SOURCE=1','-D_ALLBSD_SOURCE=1','-nostdinc++','-isysroot',SDK,'-isystem',SDK/'include','-isystem',SDK/'include/c++/v1',
        '-Wall','-Wextra','-Werror','-I',Path(header['path']).parent,'-I',SRC/'src/java.base/share/native/include','-I',SRC/'src/java.base/unix/native/include']
    units=[]
    for name in ('mutation.cpp','mutation_jni.cpp','kernel_api.cpp'):
        source=HERE/name;bind(source);obj=out/(source.stem+'.o')
        run([LLVM/'clang++.exe',*flags,'-H','-c',source,'-o',obj],'compile-'+source.stem)
        for line in Path(commands[-1]['log']['path']).read_text().splitlines():
            match=re.fullmatch(r'\.+ (.+)',line)
            if match and Path(match[1]).is_file():bind(match[1])
        assert obj.read_bytes()[:6]==b'\x7fELF\x02\x01'
        units.append(dict(source=bind(source),object=bind(obj)))
    archive=out/'libnio-mutation-orbis-v1.a';run([LLVM/'llvm-ar.exe','rcs',archive,*[u['object']['path'] for u in units]],'archive');bind(archive)
    nm=run([LLVM/'llvm-nm.exe','--defined-only',archive],'defined-symbols');required=sorted(r['symbol'] for r in inventory)
    assert sorted(re.findall(r'\bT\s+(Java_\S+)\s*$',nm,re.M))==required
    original=SDK/'lib/libc.a';bind(original);original_members=members(original)
    assert len([r for r in original_members if r['name']=='lstat.lo'])==1
    private=out/'libc-with-kernel-lstat.a';shutil.copyfile(original,private)
    run([LLVM/'llvm-ar.exe','d',private,'lstat.lo'],'omit-linux-lstat-wrapper')
    retained=members(private);assert retained==[r for r in original_members if r['name']!='lstat.lo']
    bind(private)
    imports=run([LLVM/'llvm-readelf.exe','--dyn-syms',SDK/'lib/libkernel.so'],'kernel-exports');bind(SDK/'lib/libkernel.so')
    for symbol in ('lstat','__error','sceKernelMkdir','sceKernelRmdir','sceKernelUnlink','sceKernelRename','sceKernelChmod'):
        assert re.search(r'\b'+symbol+r'\s*$',imports,re.M),symbol
    inventory_path=out/'libc-member-preservation.json';inventory_path.write_text(json.dumps(dict(original=original_members,retained=retained),indent=2)+'\n');bind(inventory_path)
    for row in inputs.values():assert binding(row['path'])==row
    value=dict(schema=1,status='compiled_six_filesystem_mutation_adapters',sourceCommit=PIN,outputDirectory=str(out),
        generatedHeader=header,javaSourceDeclaration=declaration,jniMethods=inventory,nativeBindings=required,bindingCount=6,units=units,archive=bind(archive),
        privateLibc=bind(private),originalLibc=bind(original),privateLibcMembers=bind(inventory_path),removedLibcMembers=['lstat.lo'],
        preservedLibcMembers=len(retained),kernelLstatMustRemainImported=True,metadataBytes=120,metadataFields=14,
        upstreamBodiesCopied=False,source='Independent Orbis adapters implementing pinned OpenJDK JNI contracts; existing stat ABI header reused.',
        inputs=list(inputs.values()),commands=commands,consoleTested=False,nativePlay=False,
        scope='Target objects compile with pinned generated JNI signatures and public SDK types. Only lstat.lo is omitted from a private libc archive; every other member payload is identical and in order. Full strict runtime link and desktop JNI/error/canary tests remain.')
    target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],report=str(target))))
if __name__=='__main__':main()
