"""Fix optional OpenAL data discovery without inventing a process cwd."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, os, shlex, subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
LLVM=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';NINJA=ROOT/'.deps/ninja/ninja.exe'
ORIGINAL=Path('D:/PS4-Java-Builds/openal-audioout-backend/run-20261013T215510115633Z')
HOST=Path('D:/PS4-Java-Builds/openal-audioout-backend/run-20261013T215428130073Z')

def bind(p):
 p=Path(p).resolve()
 with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)

def archive_entries(path):
 # GNU ELF and COFF libraries use different long-name terminators. Preserve
 # every payload and occurrence; only their linker indexes may be regenerated.
 raw=Path(path).read_bytes();assert raw[:8]==b'!<arch>\n'
 entries=[];offset=8;names=b'';counts={}
 while offset<len(raw):
  header=raw[offset:offset+60];assert len(header)==60 and header[58:60]==b'`\n'
  size=int(header[48:58]);body=raw[offset+60:offset+60+size];assert len(body)==size
  offset+=60+size+(size&1);label=header[:16].decode().strip()
  if label=='//':names=body;name=label
  elif label in ('/','/SYM64/'):name=label
  elif label.startswith('/'):
   start=int(label[1:]);ends=[x for x in (names.find(b'/\n',start),names.find(b'\0',start))if x>=0];assert ends
   name=names[start:min(ends)].decode()
  else:name=label.rstrip('/')
  counts[name]=counts.get(name,0)+1;entries.append(dict(name=name,identity=name+'#'+str(counts[name]),header=header,body=body))
 assert offset==len(raw)
 return entries

def main():
 target=ROOT/'artifacts/openal-cwd-build-1.74-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/openal-cwd-1.74')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 spec=importlib.util.spec_from_file_location('ordered_openal_ar',ROOT/'native/gpu/openal-v121/build.py');ar=importlib.util.module_from_spec(spec);spec.loader.exec_module(ar);ar.archive_entries=archive_entries
 commands=[];variants={};env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+env.get('PATH','')
 def run(c,label,cwd=None,expected=0):
  c=list(map(str,c));r=subprocess.run(c,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180);log=out/(label+'.log');log.write_text(r.stdout+r.stderr);commands.append(dict(command=c,cwd=str(cwd)if cwd else None,exitCode=r.returncode,expectedExitCode=expected,log=bind(log)));assert r.returncode==expected,str(log);print(label+' passed',flush=True);return r.stdout
 for label,old in [('orbis',ORIGINAL),('host',HOST),('host-cwd-unavailable',HOST)]:
  source=old/'upstream-source/core/helpers.cpp';text=source.read_text()
  needle='''    else if(auto curpath = fs::current_path(); !curpath.empty())
        DirectorySearch(curpath, ext, &results);'''
  assert text.count(needle)==2
  text=text.replace(needle,'''    else
    {
        /* The app-local search is optional. Orbis has no process cwd, and
         * throwing here escapes alcGetIntegerv's noexcept HRTF query. Keep
         * the real failure, skip only this unavailable directory, and let
         * configured/global/built-in HRTF enumeration continue normally. */
        auto ec = std::error_code{};
        auto curpath = fs::current_path(ec);
        if(!ec && !curpath.empty())
            DirectorySearch(curpath, ext, &results);
        else if(ec)
            WARN("Skipping unavailable app-local data directory: {}", ec.message());
    }''')
  if label=='host-cwd-unavailable':
   # Typed host-only filesystem response injection. No target success stub or
   # fake HRTF result: the complete real enumerator and mixer still execute.
   text=text.replace('#include "filesystem.h"','#include "filesystem.h"\nnamespace ps4java_reference {\nstatic auto unavailable_cwd(std::error_code &ec) -> fs::path { ec=std::make_error_code(std::errc::function_not_supported);return {}; }\n}\n')
   assert text.count('fs::current_path(ec)')==2
   text=text.replace('fs::current_path(ec)','ps4java_reference::unavailable_cwd(ec)')
  folder=out/label;folder.mkdir();patched=folder/'helpers.cpp';patched.write_text(text)
  ninja=run([NINJA,'-C',old/'build','-t','commands'],label+'-original-commands')
  original=shlex.split(next(l for l in ninja.splitlines()if l.endswith('/core/helpers.cpp')))
  command=list(original);command[1:1]=['-I',str(source.parent)];obj=folder/('helpers.cpp.o'if label=='orbis'else'helpers.cpp.obj')
  command[command.index('-c')+1]=str(patched);command[command.index('-o')+1]=str(obj)
  for flag in ('-MT','-MF'):command[command.index(flag)+1]=str(obj)+('.d'if flag=='-MF'else'')
  run(command,'compile-'+label+'-optional-data-search',old/'build')
  if label=='orbis':
   oldarchive=Path(json.loads((ROOT/'artifacts/gpu-openal-semaphore-build-1.21.json').read_text())['audioOutArchive']['path'])
  else:oldarchive=Path(json.loads((ROOT/'artifacts/openal-audioout-reference.json').read_text())['archive']['path'])
  original_obj=old/'build'/original[original.index('-o')+1]
  entries=ar.archive_entries(oldarchive);before=ar.member_hashes(oldarchive)
  matches=[e for e in entries if hashlib.sha256(e['body']).hexdigest()==bind(original_obj)['sha256']]
  assert len(matches)==1 and matches[0]['name']==obj.name
  identity=matches[0]['identity'];assembled=bytearray(b'!<arch>\n')
  for entry in entries:
   if entry['name']in ('/','/SYM64/'):continue
   body=obj.read_bytes()if entry['identity']==identity else entry['body']
   assembled+=entry['header'][:48]+str(len(body)).encode().ljust(10)+entry['header'][58:]+body
   if len(body)&1:assembled+=b'\n'
  archive=folder/('libopenal-cwd.a'if label=='orbis'else'libOpenAL32-cwd.a')
  if label=='orbis':
   archive.write_bytes(assembled);run([LLVM/'llvm-ar.exe','s',archive],label+'-archive-symbol-index')
  else:
   import shutil
   # Let LLVM decode/rewrite the existing COFF linker/name tables. Member
   # payload equality below still checks every retained object, in order.
   shutil.copyfile(oldarchive,archive);run([LLVM/'llvm-ar.exe','r',archive,obj],label+'-archive-symbol-index')
  after=ar.member_hashes(archive);assert list(before)==list(after)
  assert [key for key in before if before[key]!=after[key]]==[identity]
  variants[label]=dict(archive=bind(archive),originalArchive=bind(oldarchive),source=bind(patched),originalSource=bind(source),object=bind(obj),changedMembers=[identity],preservedMembers=len(before)-1,memberHashes=after,cwdFailureInjected=label=='host-cwd-unavailable')
 # Link real source-built OpenAL Soft with the existing LWJGL JNI and typed
 # AudioOut host fixture, using each actual new host archive.
 reference=json.loads((ROOT/'artifacts/openal-lwjgl-java-reference.json').read_text());old_link=next(c['command']for c in reference['commands']if '-shared'in c['command'])
 for label in ('host','host-cwd-unavailable'):
  v=variants[label];folder=Path(v['archive']['path']).parent;command=list(old_link)
  old=v['originalArchive']['path'];assert command.count(old)==1;command[command.index(old)]=v['archive']['path'];dll=folder/'lwjgl_openal.dll';command[command.index('-o')+1]=str(dll)
  run(command,label+'-actual-LWJGL-OpenAL-link');v['jniLibrary']=bind(dll)
  import shutil
  shutil.copyfile(Path(reference['outputDirectory'])/'lwjgl.dll',folder/'lwjgl.dll')
 for name in ('COPYING','LICENSE-pffft'):
  import shutil
  shutil.copyfile(ORIGINAL/'upstream-source'/name,out/name)
 report=dict(schema=1,status='optional_OpenAL_local_search_error_handling_compiled',outputDirectory=str(out),variants=variants,
  actualTargetCwdImplemented=False,processCwdFaked=False,optionalLocalSearchOnlySkippedOnError=True,builtinAndConfiguredHrtfPreserved=True,
  sourceFix='Use current_path(error_code) and skip unavailable optional local path; no exception across noexcept ALC query',commands=commands,builder=bind(__file__),consoleTested=False)
 target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(target),archive=variants['orbis']['archive'])))

if __name__=='__main__':main()
