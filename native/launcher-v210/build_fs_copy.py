from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,shutil,hashlib
target=ROOT/'artifacts/launcher-fs-copy-1.98-v1.json';assert not target.exists()
base=json.loads((ROOT/'artifacts/nio-fs-build-v1.json').read_text());old=Path(base['archive']['path']);assert bind(old)['sha256']==base['archive']['sha256']
out=Path('G:/OrbisCraft-Builds/launcher-fs-copy-2.10')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True);commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,capture_output=True,text=True,errors='replace',timeout=150);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);print(label+' passed',flush=True);return r.stdout+r.stderr
jdk=ROOT/'.deps/jdk-17.0.16+8';flags=['-std=c++17','-O2','-static','-I',HERE/'core','-I',ROOT/'native/nio-fs-v1','-I',jdk/'include','-I',jdk/'include/win32']
for name,source,args in [('old',ROOT/'native/nio-fs-v1/orbis_fs.cpp',['legacy']),('new',HERE/'orbis_fs.cpp',[])]:
 run([LLVM/'clang++.exe',*flags,source,HERE/'core/copy_file.cpp',HERE/'fs_reference.cpp','-o',out/(name+'.exe')],'compile-real-'+name+'-filesystem-backend')
 run([out/(name+'.exe'),*args],'execute-'+name+'-copy-mode-and-streaming')
cmd=list(next(c['command']for c in base['commands']if '-c'in c['command']and Path(c['command'][c['command'].index('-c')+1]).name=='orbis_fs.cpp'))
cmd[1:1]=['-I',str(ROOT/'native/nio-fs-v1')];cmd[cmd.index('-c')+1]=str(HERE/'orbis_fs.cpp');obj=out/'orbis_fs.o';cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-actual-Orbis-filesystem')
archive=out/'libnio-fs-copy-orbis.a';shutil.copyfile(old,archive);run([LLVM/'llvm-ar.exe','r',archive,obj],'replace-only-filesystem-open-mode-member')
members=subprocess.check_output([LLVM/'llvm-ar.exe','t',archive],text=True).splitlines();changed=[];retained={}
for name in members:
 a=subprocess.check_output([LLVM/'llvm-ar.exe','p',old,name]);b=subprocess.check_output([LLVM/'llvm-ar.exe','p',archive,name])
 if a!=b:changed.append(name)
 else:retained[name]=hashlib.sha256(a).hexdigest()
assert changed==['orbis_fs.o'] and len(retained)==2
image=json.loads((ROOT/'artifacts/launcher-modulepath-1.95-v1.json').read_text())['bootImage'];assert bind(image['path'])==image
run([jdk/'bin/jimage.exe','extract','--include','glob:**/sun/nio/fs/UnixCopyFile.class','--dir',out/'image-api',image['path']],'extract-exact-boot-copy-API')
api=out/'image-api/java.base/sun/nio/fs/UnixCopyFile.class';signature=run([jdk/'bin/javap.exe','-p','-s',api],'inspect-real-UnixCopyFile-native-contract');assert 'descriptor: (IIJ)V'in signature and 'native void transfer(int, int, long)'in signature
target.write_text(json.dumps(dict(schema=1,status='old_copy_mode_EINVAL_reproduced_new_native_backend_and_transfer_regressions_pass',outputDirectory=str(out),originalArchive=bind(old),archive=bind(archive),source=bind(HERE/'orbis_fs.cpp'),copySource=bind(HERE/'core/copy_file.cpp'),copyHeader=bind(HERE/'core/copy_file.h'),fixture=bind(HERE/'fs_reference.cpp'),bootCopyClass=bind(api),changedArchiveMembers=changed,retainedArchiveMembers=retained,commands=commands,flagsAndExclusivityPreserved=True,fileTypeBitsDiscardedOnlyForCreationPermissions=True,partialTransfersExact=True,cancellationAndNativeErrorsPreserved=True,actualJavaCopyMethodExecutedOnPs4=False,physicalPs4Verified=False),indent=2)+'\n');print(target)
