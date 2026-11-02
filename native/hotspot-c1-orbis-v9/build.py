"""Correct the confirmed native SIGFPE-code mismatch in two C1 units only."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,re,shlex,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def bind(p):
 p=Path(p).resolve()
 with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
 return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
def archive_members(path):
 rows=[];names=b''
 with Path(path).open('rb') as f:
  assert f.read(8)==b'!<arch>\n'
  while True:
   header=f.read(60)
   if not header:break
   assert len(header)==60 and header[-2:]==b'`\n'
   name=header[:16].decode('ascii').strip();size=int(header[48:58]);data=f.read(size);assert len(data)==size
   if size%2:assert len(f.read(1))==1
   if name=='//':names=data;continue
   if name in ['/','/SYM64/']:continue
   if name.startswith('#1/'):
    n=int(name[3:]);name=data[:n].decode('utf-8').rstrip('\0');data=data[n:]
   elif name.startswith('/'):
    start=int(name[1:]);name=names[start:names.index(b'/\n',start)].decode('utf-8')
   else:name=name.rstrip('/')
   rows.append(dict(name=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 assert len({x['name'] for x in rows})==len(rows);return rows
def main():
 target=ROOT/'artifacts/hotspot-c1-orbis-fpe-v9.json';assert not target.exists()
 osPath=ROOT/'artifacts/hotspot-c1-orbis-os-v4.json';osReport=json.loads(osPath.read_text(encoding='utf-8'))
 corePath=ROOT/'artifacts/hotspot-c1-orbis-core-v5.json';core=json.loads(corePath.read_text(encoding='utf-8'))
 diag=next(x for x in core['units'] if Path(x['source']['path']).name=='signals_posix.cpp')
 baselinePath=ROOT/'artifacts/c1-standalone-build-1.66-v1.json';baseline=json.loads(baselinePath.read_text(encoding='utf-8'))
 reference=ROOT/'.deps/ps4-reference-notes/freebsd9-signal/sys_sys_signal.h';ref=reference.read_text(encoding='utf-8')
 assert re.search(r'#define FPE_INTOVF\s+1\b',ref) and re.search(r'#define FPE_INTDIV\s+2\b',ref)
 sdk=ROOT/'.deps/openorbis-0.5.4/include/signal.h';sdktext=sdk.read_text(encoding='utf-8');assert re.search(r'#define FPE_INTDIV\s+1\b',sdktext) and re.search(r'#define FPE_INTOVF\s+2\b',sdktext)
 assert bind(baseline['archive']['path'])==baseline['archive']
 oldSource=ROOT/'native/hotspot-c1-orbis-v4/os_bsd_x86.cpp';assert bind(oldSource)==next(x for x in osReport['inputs'] if x['path']==str(oldSource))
 out=Path('D:/PS4-Java-Builds/hotspot-c1-fpe-v9')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';env=os.environ.copy();env['PATH']=str(llvm)+os.pathsep+env.get('PATH','');commands=[]
 def run(c,label):
  c=list(map(str,c));execution=c
  if sum(map(len,c))>20000:
   rsp=out/(label+'.rsp');parts=[s.replace('\\','/') for s in c[1:]];rsp.write_text('\n'.join(subprocess.list2cmdline([s]) for s in parts)+'\n',encoding='utf-8');assert shlex.split(rsp.read_text(encoding='utf-8'))==parts;execution=[c[0],'@'+str(rsp)]
  r=subprocess.run(execution,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240,env=env);log=out/(label+'.log');log.write_text(r.stdout+r.stderr,encoding='utf-8');commands.append(dict(command=c,exitCode=r.returncode,log=bind(log)));assert not r.returncode,str(log);return r.stdout
 # Preserve complete upstream notices and all existing context/signal logic.
 source=out/'os_bsd_x86.cpp';shutil.copyfile(oldSource,source)
 objects=[]
 oscmd=list(osReport['commands'][-1]['command']);assert '-c' in oscmd
 for name,src,cmd in [('os_bsd_x86.o',source,oscmd),('os-posix-signals_posix.o',Path(diag['source']['path']),list(diag['command']))]:
  obj=out/name;cmd[1:1]=['-include',str(HERE/'native_fpe_codes.hpp')];cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);run(cmd,'compile-'+name);objects.append(bind(obj))
 # Target preprocessing proves which numbers the real native handler/labels
 # see after OpenOrbis headers, rather than testing only a host replacement.
 probe=out/'probe_fpe.cpp';probe.write_text('#include <signal.h>\n',encoding='utf-8')
 flags=oscmd[:oscmd.index('-c')];oldDefs=run(flags+['-E','-dM',probe],'target-old-macros');newDefs=run(flags+['-include',HERE/'native_fpe_codes.hpp','-E','-dM',probe],'target-corrected-macros')
 def macro(text,name):return int(re.search(r'^#define '+name+r'\s+([0-9]+)\s*$',text,re.M).group(1))
 assert (macro(oldDefs,'FPE_INTDIV'),macro(oldDefs,'FPE_INTOVF'))==(1,2)
 assert (macro(newDefs,'FPE_INTDIV'),macro(newDefs,'FPE_INTOVF'),macro(newDefs,'FPE_FLTDIV'))==(2,1,3)
 # Execute the literal handler predicate and diagnostic label rows with old
 # versus new macro definitions. Do not broaden to all FPE signals/opcodes.
 original=oldSource.read_text(encoding='utf-8');start=original.index('      if (sig == SIGFPE  &&');end=original.index(' {',start);condition=original[start:end].strip()[3:]
 assert condition.startswith('(') and 'FPE_INTDIV' in condition and 'FPE_INTOVF' not in condition
 signaltext=Path(diag['source']['path']).read_text(encoding='utf-8')
 labelrows='\n'.join(line for line in signaltext.splitlines() if re.search(r'\{ SIGFPE,\s+FPE_',line))
 assert labelrows.count('FPE_INTDIV')==2 and labelrows.count('FPE_INTOVF')==2
 hostsrc=out/'test_fpe.cpp'
 hostsrc.write_text('''#include <signal.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define MACOS_ONLY(x)
#undef FPE_INTDIV
#undef FPE_INTOVF
#undef FPE_FLTDIV
#undef FPE_FLTOVF
#undef FPE_FLTUND
#undef FPE_FLTRES
#undef FPE_FLTINV
#undef FPE_FLTSUB
#define FPE_INTDIV 1
#define FPE_INTOVF 2
#define FPE_FLTDIV 3
#define FPE_FLTOVF 4
#define FPE_FLTUND 5
#define FPE_FLTRES 6
#define FPE_FLTINV 7
#define FPE_FLTSUB 8
struct Info {int si_code;};
bool old_branch(int sig,int code){Info value={code};Info* info=&value;return '''+condition+''';}
struct Label {int sig,code;const char* name;const char* description;};
Label old_labels[]={
'''+labelrows+'''
};
#define __ORBIS__ 1
#include "native_fpe_codes.hpp"
bool new_branch(int sig,int code){Info value={code};Info* info=&value;return '''+condition+''';}
Label new_labels[]={
'''+labelrows+'''
};
int main(){unsigned checks=0;
assert(!old_branch(SIGFPE,2)&&old_branch(SIGFPE,1));checks++;
for(int sig: {0,SIGFPE,SIGSEGV,SIGILL})for(int code=-2;code<17;code++){
 assert(new_branch(sig,code)==(sig==SIGFPE&&(code==2||code==3)));checks++;
}
assert(!new_branch(SIGFPE,1));checks++;
assert(new_labels[0].code==2&&!strcmp(new_labels[0].name,"FPE_INTDIV"));checks++;
assert(new_labels[1].code==1&&!strcmp(new_labels[1].name,"FPE_INTOVF"));checks++;
assert(old_labels[0].code==1&&old_labels[1].code==2);checks++;
for(unsigned i=2;i<sizeof(new_labels)/sizeof(new_labels[0]);i++){assert(new_labels[i].code==old_labels[i].code);checks++;}
printf("{\\"classificationChecks\\":%u,\\"allFpeFallbackAdded\\":false}\\n",checks);
}
''',encoding='utf-8')
 host=out/'test_fpe.exe';run([llvm/'clang++.exe','-std=c++17','-O2','-include','initializer_list','-I',HERE,hostsrc,'-o',host],'compile-exact-fpe-predicate');hostResult=json.loads(run([host],'exact-fpe-predicate-checks'));assert hostResult['classificationChecks']>=80
 context=out/'test_context.exe';run([llvm/'clang++.exe','-std=c++17','-O2','-include','initializer_list',ROOT/'native/hotspot-c1-orbis-v4/test_context.cpp','-o',context],'compile-preserved-context-checks');assert 'C1_CONTEXT_CHECKS 97' in run([context],'context-97-checks')
 archive=out/'libhotspot-orbis-c1-native-fpe.a';shutil.copyfile(baseline['archive']['path'],archive);before=archive_members(archive)
 run([llvm/'llvm-ar.exe','r',archive,*[x['path'] for x in objects]],'replace-only-fpe-handler-labels');after=archive_members(archive)
 assert [x['name'] for x in before]==[x['name'] for x in after]
 changed=[dict(before=a,after=b) for a,b in zip(before,after) if a!=b];assert {x['after']['name'] for x in changed}=={'os_bsd_x86.o','os-posix-signals_posix.o'}
 # Retain ordinary strict linking: no undefined-symbol suppression or code
 # stubs are introduced. This ELF keeps 1.66 identity and is never delivered.
 link=list(baseline['commands'][-1]['command']);assert link.count(baseline['archive']['path'])==1;link[link.index(baseline['archive']['path'])]=str(archive);elf=out/'fpe-layout-link-only.elf';link[link.index('-o')+1]=str(elf);run(link,'strict-link-fpe-adapter')
 result=dict(schema=1,status='native_FPE_INTDIV_code2_handler_and_diagnostic_labels_corrected_and_strictly_linked',outputDirectory=str(out),script=bind(__file__),header=bind(HERE/'native_fpe_codes.hpp'),publicReference=bind(reference),publicReferenceUrl='https://raw.githubusercontent.com/freebsd/freebsd-src/releng/9.0/sys/sys/signal.h',sdkHeader=bind(sdk),oldOsSource=bind(oldSource),osSource=bind(source),diagnosticSource=diag['source'],baseline=bind(baselinePath),osBaseline=bind(osPath),coreBaseline=bind(corePath),objects=objects,archive=bind(archive),elf=bind(elf),commands=commands,changedArchiveMembers=changed,unchangedArchiveMembers=len(before)-2,oldNativeClassification=dict(FPE_INTDIV=1,FPE_INTOVF=2),correctedNativeClassification=dict(FPE_INTDIV=2,FPE_INTOVF=1,FPE_FLTDIV=3),hostChecks=hostResult,contextChecks=97,existingMetadataContinuationUnchanged=True,allFpeFallbackAdded=False,instructionOpcodeFallbackAdded=False,contextLayoutChanged=False,workingZeroOrGameVmChanged=False,consoleRecoveryVerified=False,scope='Actual1.67 SIGFPE code2 at C1IDIV19/0 matches publicBSD native divide-zero. Only two integer FPE constant definitions are corrected in two C1 translation units. Existing Java-thread-state checks and implicit-exception metadata continuation remain unchanged; native integer-overflow code1 and unrelated codes are rejected. Host predicate/label/preprocessor/context checks do not establish target exception recovery or later GC/safepoint success.')
 target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(report=str(target),archive=str(archive),changed=2,unchanged=len(before)-2,classificationChecks=hostResult['classificationChecks'])))
if __name__=='__main__':main()
