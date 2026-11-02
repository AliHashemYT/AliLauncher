"""Exercise generated policy guards on PC; this does not execute a target JVM."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
out = ROOT / 'build/openjdk-ps4/priority-reference'
out.mkdir(exist_ok=True)
spec = importlib.util.spec_from_file_location('overlays', ROOT / 'native/openjdk/prepare-source.py')
overlays = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlays)
generated = ROOT / 'build/openjdk-ps4/overlays/orbis_threads.cpp'
text = generated.read_text(encoding='utf-8')
header = (ROOT / '.deps/openjdk17-bsd/src/hotspot/share/runtime/os.hpp').read_text(encoding='utf-8')


def declaration(text, anchor):
    start = text.index(anchor)
    return text[start:text.index('};', start) + 2]


source = '#include <cassert>\n#include <cstddef>\n'
source += declaration(header, 'enum OSReturn {') + '\n'
source += declaration(header, 'enum ThreadPriority {') + '\n'
source += '''
struct Thread {};
bool UseThreadPriorities;
int ThreadPriorityPolicy;
class os {
public:
  static int java_to_os_priority[CriticalPriority + 1];
  static OSReturn set_native_priority(Thread*, int);
  static OSReturn get_native_priority(const Thread*, int*);
};
'''
source += declaration(text, 'int os::java_to_os_priority[CriticalPriority + 1] = {') + '\n'
source += overlays.extract_function(text, 'OSReturn os::set_native_priority(') + '\n'
source += overlays.extract_function(text, 'OSReturn os::get_native_priority(') + '\n'
source += '''
int main() {
  Thread thread;
  int value = -123;
  UseThreadPriorities = true; ThreadPriorityPolicy = 0;
  assert(os::set_native_priority(&thread, 999999) == OS_OK);
  assert(os::get_native_priority(&thread, &value) == OS_OK);
  assert(value == os::java_to_os_priority[NormPriority]);
  UseThreadPriorities = false; ThreadPriorityPolicy = 1;
  assert(os::set_native_priority(&thread, -999999) == OS_OK);
  assert(os::get_native_priority(&thread, &value) == OS_OK);
  assert(value == os::java_to_os_priority[NormPriority]);
  UseThreadPriorities = true;
  for (int unsupported : {1, 2, -1}) {
    ThreadPriorityPolicy = unsupported;
    assert(os::set_native_priority(&thread, 0) == OS_ERR);
    value = -123;
    assert(os::get_native_priority(&thread, &value) == OS_ERR && value == -1);
  }
  assert(os::get_native_priority(&thread, nullptr) == OS_ERR);
  return 0;
}
'''
source = source.replace('#include <cassert>', '#include <cassert>\n#include <initializer_list>')
test_source, executable = out / 'policy.cpp', out / 'policy.exe'
test_source.write_text(source, encoding='utf-8')
compile_command = [str(ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'),
                   '-std=c++17', '-O2', '-static', str(test_source), '-o', str(executable)]
subprocess.run(compile_command, check=True, capture_output=True)
result = subprocess.run([str(executable)], capture_output=True)
report = {'schema': 1, 'evidence': 'desktop-policy-reference',
          'status': 'passed' if result.returncode == 0 else 'failed',
          'exitCode': result.returncode, 'consoleTested': False, 'javaExecuted': False,
          'scope': 'Exact generated priority guards with minimal Thread declarations; no scheduling API or JVM execution',
          'cases': ['policy zero leaves OS priority untouched', 'disabled priorities override active policy',
                    'active policies rejected', 'null priority output rejected'],
          'generatedOverlaySha256': hashlib.sha256(generated.read_bytes()).hexdigest(),
          'testSourceSha256': hashlib.sha256(test_source.read_bytes()).hexdigest(),
          'compileCommand': compile_command}
(ROOT / 'artifacts/openjdk-priority-policy-reference.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'status': report['status'], 'javaExecuted': False, 'consoleTested': False}))
if result.returncode:
    raise SystemExit('Priority guard reference failed')
