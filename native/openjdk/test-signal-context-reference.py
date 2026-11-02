"""Execute the production register-prefix reader with bounded malformed inputs."""
import hashlib
import json
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[2]
out = root / 'build/openjdk-signal-context-reference'
out.mkdir(parents=True, exist_ok=True)
source = root / 'native/openjdk/orbis_signal_context.cpp'
header = source.with_suffix('.h')
fixture = out / 'reference.cpp'
fixture.write_text(r'''
#include "orbis_signal_context.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
static unsigned cases = 0;
#define CHECK(value) do { ++cases; if (!(value)) { printf("FAIL line %d\n",__LINE__); return 1; } } while (0)
int main() {
    alignas(8) uint64_t words[34] = {};
    words[28]=0x400100; words[31]=0x900008; words[17]=0x900050;
    words[29]=0x43; words[32]=0x3b; words[33]=1152; words[30]=0x202;
    struct { uint64_t before; Ps4jvmSignalContext value; uint64_t after; }
        out={0x194838fedab90123ULL,{},0x194838fedab90123ULL};
    uint64_t original[34]; memcpy(original,words,sizeof(words));
    CHECK(ps4jvm_read_signal_context(words,sizeof(words),&out.value)==0);
    CHECK(out.value.pc==words[28] && out.value.sp==words[31] && out.value.fp==words[17]);
    CHECK(out.value.flags==0x202 && out.value.length==1152 && out.value.prefix_bytes==64);
    CHECK(out.before==out.after && out.before==0x194838fedab90123ULL);
    CHECK(memcmp(original,words,sizeof(words))==0);
    CHECK(ps4jvm_read_signal_context(words,sizeof(words),nullptr)==EINVAL);
    CHECK(ps4jvm_read_signal_context(nullptr,sizeof(words),&out.value)==EINVAL && !out.value.pc);
    CHECK(ps4jvm_read_signal_context((void*)8,sizeof(words),&out.value)==EINVAL);
    CHECK(ps4jvm_read_signal_context((char*)words+1,sizeof(words)-1,&out.value)==EINVAL);
    for (size_t length: {size_t(0),size_t(64),size_t(256),size_t(271)}) {
        CHECK(ps4jvm_read_signal_context(words,length,&out.value)==EINVAL && !out.value.length);
    }
    for (unsigned index: {29U,32U,33U,28U,31U,17U}) {
        const uint64_t saved=words[index]; words[index]=1;
        CHECK(ps4jvm_read_signal_context(words,sizeof(words),&out.value)==EPROTO && !out.value.pc);
        words[index]=saved;
    }
    words[17]=0;
    CHECK(ps4jvm_read_signal_context(words,sizeof(words),&out.value)==0 && out.value.fp==0);
    words[17]=original[17];
    CHECK(ps4jvm_read_signal_context(words,sizeof(words),(Ps4jvmSignalContext*)(words+10))==EINVAL);
    CHECK(memcmp(original,words,sizeof(words))==0);
    CHECK(ps4jvm_read_signal_context((void*)(UINTPTR_MAX-16),sizeof(words),&out.value)==EINVAL);
    CHECK(out.before==out.after && out.before==0x194838fedab90123ULL);
    printf("PASS: %u production signal-context boundary checks\n",cases);
}
'''.replace('#include <errno.h>', '#include <errno.h>\n#include <initializer_list>'))
llvm = root / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
exe = out / 'reference.exe'
command = [str(llvm / 'clang++.exe'), '-std=c++17', '-O2', '-static', '-I', str(source.parent),
           str(source), str(fixture), '-o', str(exe)]
subprocess.run(command, check=True, capture_output=True, text=True)
result = subprocess.run([str(exe)], capture_output=True, text=True, check=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = {'schema': 1, 'status': 'passed', 'source': str(source), 'sourceSha256': sha(source),
          'header': str(header), 'headerSha256': sha(header), 'command': command,
          'output': result.stdout.strip(), 'consoleTested': False, 'javaExecuted': False,
          'scope': 'Bounded production saved-PC/SP/FP reader; no saved-context writes or fault recovery'}
(root / 'artifacts/openjdk-signal-context-reference.json').write_text(json.dumps(report, indent=2)+'\n')
print(result.stdout.strip())
