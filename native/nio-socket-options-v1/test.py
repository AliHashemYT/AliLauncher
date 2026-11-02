"""Execute exact production option/helper bodies with real JNI and injected OS."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,importlib.util,json,os,re,subprocess
from build import ROOT,HERE,SRC,SDK,LLVM,JDK,binding

def main():
 target=ROOT/'artifacts/nio-socket-options-reference-v1.json';assert not target.exists()
 out=Path('D:/PS4-Java-Builds/nio-socket-options-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 inputs={};commands=[]
 def bind(p,row=None):
  value=binding(p)
  if row:assert value==row,str(p)
  inputs[value['path']]=value;return value
 bind(__file__);bind(HERE/'reference.h');bind(HERE/'reference.cpp');bp=ROOT/'artifacts/nio-socket-options-build-v1.json';build=json.loads(bp.read_text());bind(bp)
 for row in build['inputs']:bind(row['path'],row)
 assert not build['productionBodiesChanged'] and not build['sysctlHeaderAvailable']
 helper=ROOT/'native/openjdk/prepare-source.py';spec=importlib.util.spec_from_file_location('option_reference_extract',helper);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract);bind(helper)
 raw={};constants={}
 for relative in ('sys/socket.h','netinet/in.h','netinet/tcp.h','bits/errno.h'):
  p=SDK/'include'/relative;bind(p);raw[relative]=p.read_text()
 needed={'SOL_SOCKET','SOCK_STREAM','SOCK_DGRAM','SO_TYPE','SO_LINGER','SO_SNDBUF','SO_RCVBUF','SO_KEEPALIVE','SO_REUSEADDR','SO_REUSEPORT','IPPROTO_IP','IPPROTO_TCP','IP_TOS','IP_MULTICAST_TTL','IP_MULTICAST_LOOP','TCP_NODELAY','EBADF','EINVAL','EACCES','EINTR','EIO'}
 for text in raw.values():
  for match in re.finditer(r'^#\s*define\s+([A-Z][A-Z0-9_]*)\s+(0x[0-9a-fA-F]+|[0-9]+)\b',text,re.M):
   name=match[1]
   if name in needed:
    raw_value=match[2];value=int(raw_value,8 if raw_value.startswith('0') and len(raw_value)>1 and not raw_value.startswith('0x') else 0)
    if name in constants:assert constants[name]==value,name
    constants[name]=value
 assert set(constants)==needed,(set(needed)-set(constants))
 types='#pragma once\n#include <stdint.h>\n#include <stddef.h>\ntypedef unsigned socklen_t;\ntypedef unsigned char u_char;\n'
 types+=extract.extract_function(raw['sys/socket.h'],'struct linger {')+';\n'
 for name,value in constants.items():types+='#undef '+name+'\n#define '+name+' '+str(value)+'\n'
 p=out/'target_option_types.h';p.write_text(types);bind(p)
 original=Path(build['source']['path']);bind(original,build['source']);text=original.read_text();code=text.split('*/',1)[0]+'*/\n#include "reference.h"\n';proof=[]
 for row in build['jniMethods']:
  body=extract.extract_function(text,row['symbol']+'(');proof.append(dict(symbol=row['symbol'],sha256=hashlib.sha256(body.encode()).hexdigest()));code+='JNIEXPORT '+row['returnType']+' JNICALL\n'+body+'\n'
 for signature in ('int\nNET_GetSockOpt(', 'int\nNET_SetSockOpt('):
  body=extract.extract_function(text,signature);proof.append(dict(signature=signature,sha256=hashlib.sha256(body.encode()).hexdigest()));code+=body+'\n'
 unit=out/'actual_option_bodies.c';unit.write_text(code);bind(unit)
 env=dict(os.environ);env['PATH']=str(LLVM)+os.pathsep+str(JDK/'bin')+os.pathsep+env.get('PATH','')
 for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
 def run(c,n):
  c=list(map(str,c));bind(c[0]);p=subprocess.run(c,env=env,capture_output=True,text=True,errors='replace',timeout=120);log=out/(n+'.log');log.write_text(p.stdout+p.stderr);commands.append(dict(command=c,exitCode=p.returncode,log=bind(log)));assert p.returncode==0,str(log);return p.stdout
 flags=['-O1','-g','-D_ALLBSD_SOURCE=1']
 for p in (HERE,out,Path(build['generatedHeader']['path']).parent,JDK/'include',JDK/'include/win32',SRC/'src/java.base/share/native/libjava',SRC/'src/java.base/windows/native/libjava'):flags+=['-I',p]
 objects=[]
 for src in (unit,HERE/'reference.cpp'):
  obj=out/(src.stem+'.o');cpp=src.suffix=='.cpp';run([LLVM/('clang++.exe' if cpp else 'clang.exe'),'-std='+('c++17' if cpp else 'c11'),*flags,'-c',src,'-o',obj],'compile-'+src.stem);bind(obj);objects.append(obj)
 exe=out/'reference.exe';run([LLVM/'clang++.exe',*objects,'-o',exe],'link');bind(exe);bind(JDK/'bin/server/jvm.dll')
 result=run([exe,JDK/'bin/server/jvm.dll'],'execute');match=re.search(r'SOCKET_OPTIONS_REFERENCE_PASS checks=(\d+) create=0 destroy=0',result);assert match
 value=dict(schema=1,status='passed_actual_socket_option_and_bsd_helper_bodies_with_real_jni',build=bind(bp),checks=int(match[1]),productionBodies=proof,actualDesktopJniExecuted=True,osBoundaryInjected=True,hostNetworkingUsed=False,
  targetConstants=constants,lingerBytes=8,bufferFallbackCap=65536,bufferReceiveFloor=1024,consoleTested=False,nativePlay=False,inputs=list(inputs.values()),commands=commands,outputDirectory=str(out),
  scope='Actual pinned two JNI methods and two BSD helpers execute with real FileDescriptor JNI fields, exact extracted target constants/linger layout and injected syscalls. Integer/byte/linger conversions, buffer floor/cap, reuse ordering, errno exceptions and guarded helper data are checked. OS contracts provide full expected widths on successful JNI gets. No target socket-option/IP/multicast/IPv6/DNS/TLS or full transport claim.')
 target.write_text(json.dumps(value,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(status=value['status'],checks=value['checks'],report=str(target))))
if __name__=='__main__':main()
