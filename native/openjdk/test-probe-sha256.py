"""Cross-check streaming file hashes against Python's independent implementation."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile

root=Path(__file__).resolve().parents[2]
clang=root/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
cases=0
with tempfile.TemporaryDirectory(prefix='ps4java-sha-',dir='D:/PS4-Java-Builds') as directory:
    out=Path(directory)
    source=out/'hash.cpp'
    source.write_text(r'''
#include "probe_sha256.h"
#include <stdio.h>
#include <stdlib.h>
int main(int argc,char** argv) {
  if(argc!=3)return 1;
  unsigned chunk=atoi(argv[2]);if(!chunk||chunk>65536)return 1;
  FILE* f=fopen(argv[1],"rb");if(!f)return 1;
  Ps4ProbeSha256 hash;unsigned char data[65536];size_t n;
  while((n=fread(data,1,chunk,f)))hash.update(data,n);
  if(ferror(f)||fclose(f))return 1;
  char hex[65];hash.finish(hex);puts(hex);
}
''')
    exe=out/'hash.exe'
    subprocess.run([str(clang),'-std=c++17','-O2','-I',str(root/'native/openjdk'),str(source),'-o',str(exe)],check=True,capture_output=True)
    # Includes empty/abc, padding boundaries, arbitrary bytes and a million 'a'.
    payloads=[b'',b'abc',b'a'*1000000]+[bytes((i*137+23)&255 for i in range(n)) for n in (1,55,56,57,63,64,65,127,128,129,16383,16384,16385,1048577)]
    for payload in payloads:
        file=out/'input.bin';file.write_bytes(payload)
        expected=hashlib.sha256(payload).hexdigest()
        for chunk in (1,7,64,16384,65536):
            actual=subprocess.run([str(exe),str(file),str(chunk)],capture_output=True,text=True,check=True).stdout.strip()
            assert actual==expected,(len(payload),chunk,actual,expected)
            cases+=1
report={'schema':1,'status':'passed','cases':cases,'header':str(root/'native/openjdk/probe_sha256.h'),
        'headerSha256':hashlib.sha256((root/'native/openjdk/probe_sha256.h').read_bytes()).hexdigest(),
        'scope':'Streaming SHA256 cross-check; Windows reference, no console/Java execution'}
(root/'artifacts/openjdk-probe-sha256-reference.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'passed','cases':cases}))
