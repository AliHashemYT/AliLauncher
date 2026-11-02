"""Cross-check actual compiled Java native signatures with C++ registered table/counts."""
from common import ROOT,HERE,LLVM,bind
from pathlib import Path
from datetime import datetime,timezone
import json,re,subprocess,os
out=Path('G:/OrbisCraft-Builds/auth-bindings-2.25')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
buildPath=ROOT/'artifacts/native-launcher-build-2.25-v4.json';build=json.loads(buildPath.read_text());jdk=ROOT/'.deps/jdk-17.0.16+8';env=dict(os.environ)
for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
commands=[]
def run(c,label):
 c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,timeout=90);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));assert not r.returncode,str(p);return r.stdout
def extract(path):
 t=path.read_text();m=re.search(r'JNINativeMethod\s+(\w+)\[\]\s*=\s*\{',t);assert m
 array=m[1];a=m.end()-1;depth=0;end=None
 for i in range(a,len(t)):
  if t[i]=='{':depth+=1
  elif t[i]=='}':
   depth-=1
   if depth==0:end=i+1;break
 initializer=t[a:end];initializer=re.sub(r'\(void\*\)\s*\w+','(void*)placeholder',initializer)
 m=re.search(r'RegisterNatives\(\w+,'+array+',',t);assert m;a=m.end();depth=0
 for i in range(a,len(t)):
  if t[i]=='(':depth+=1
  elif t[i]==')':
   if depth==0:end=i;break
   depth-=1
 return array,initializer,t[a:end]
rows=[('ui',HERE/'auth/native_ui.cpp','org.ps4java.auth.NativeAccountUi'),('handoff',HERE/'auth/handoff.cpp','org.ps4java.auth.LauncherAccount'),('save',HERE/'auth/platform_session.cpp','org.ps4java.auth.PlatformSession'),('files',HERE/'core/file_budget.cpp','org.ps4java.launch.FileBudget'),('old_ui',ROOT/'native/launcher-v189/auth/native_ui.cpp','org.ps4java.auth.NativeAccountUi')]
cpp='#include <stdio.h>\n#include <jni.h>\n'
for ns,path,klass in rows:
 array,initializer,count=extract(path)
 cpp+='namespace '+ns+' {void placeholder(){} JNINativeMethod '+array+'[]='+initializer+';void dump(){int registered='+count+';for(int i=0;i<registered;i++)printf("'+ns+'\\t%s\\t%s\\n",'+array+'[i].name,'+array+'[i].signature);}}\n'
cpp+='int main(){'+''.join(ns+'::dump();'for ns,_,_ in rows)+'}\n';source=out/'actual-registration-tables.cpp';source.write_text(cpp)
run([LLVM/'clang++.exe','-std=c++17','-O2','-static','-I',jdk/'include','-I',jdk/'include/win32',source,'-o',out/'reference.exe'],'compile-real-registration-table-counts')
text=run([out/'reference.exe'],'evaluate-real-registration-counts');actual={ns:set()for ns,_,_ in rows}
for line in text.splitlines():ns,name,desc=line.split('\t');actual[ns].add((name,desc))
result=[]
for ns,path,klass in rows:
 text=run([jdk/'bin/javap.exe','-classpath',build['observerJar']['path'],'-p','-s',klass],ns+'-actual-Java-descriptors')
 expected=set();lines=text.splitlines()
 for i,line in enumerate(lines):
  m=re.search(r'\bnative\b.+?\b(\w+)\(',line)
  if m:expected.add((m[1],lines[i+1].split('descriptor:',1)[1].strip()))
 if ns=='old_ui':assert expected-actual[ns]=={('abortToLauncher','()I')},expected-actual[ns]
 else:assert expected==actual[ns],(klass,expected-actual[ns],actual[ns]-expected)
 result.append(dict(className=klass,source=bind(path),registeredCount=len(actual[ns]),declaredCount=len(expected),historicalDefectDetected=ns=='old_ui'))
target=ROOT/'artifacts/native-auth-bindings-2.25-v4.json';assert not target.exists();target.write_text(json.dumps(dict(schema=1,status='actual_compiled_Java_native_bindings_and_Cpp_counts_match',build=bind(buildPath),tables=result,commands=commands,physicalQrTested=False),indent=2)+'\n');print(target)
