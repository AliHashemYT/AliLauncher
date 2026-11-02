"""Adapt genuine Java25 pthread/POSIX code with existing Orbis ABI fixes."""
from common import *
import importlib.util
spec=importlib.util.spec_from_file_location('jdk17_port_helpers',ROOT/'native/openjdk/prepare-source.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
base=json.loads((ROOT/'artifacts/java25-orbis-extended-v1.json').read_text(encoding='utf8'))
out=output('java25-orbis-platform');commands=[];sources=[]
threads,thread_policy=helper.prepare_threads(SOURCE/'src/hotspot/os/bsd/os_bsd.cpp',out)
text=threads.read_text(encoding='utf8')
text='#include "os_bsd.hpp"\n#include "os_posix.hpp"\n#include "memory/iterator.hpp"\n#include "runtime/objectMonitor.hpp"\n#include "runtime/threads.hpp"\n'+text
assert text.count('int os::Bsd::_page_size = -1;')==1
text=text.replace('int os::Bsd::_page_size = -1;','// Java25 page size is owned by OSInfo, initialized by the platform adapter.')
threads.write_text(text,encoding='utf8')
posix,posix_policy=helper.prepare_source(SOURCE/'src/hotspot/os/posix/os_posix.cpp',out)
text=posix.read_text(encoding='utf8')
old='mincore(loop_base, pages_to_query * page_sz, vec)';assert text.count(old)==1
text=text.replace(old,'mincore(loop_base, pages_to_query * page_sz, reinterpret_cast<unsigned char*>(vec))')
assert text.count('clock_tics_per_sec = CLK_TCK;')==1
text=text.replace('clock_tics_per_sec = CLK_TCK;','clock_tics_per_sec = checked_cast<int>(sysconf(_SC_CLK_TCK));\n  guarantee(clock_tics_per_sec > 0, "Orbis process clock tick query failed");')
posix.write_text(text,encoding='utf8')
flags=base['units'][0]['command'];flags=flags[:flags.index('-c')]
engine=json.loads((ROOT/'artifacts/alilauncher-build-2.31.json').read_text(encoding='utf8'))
policy=json.loads(Path(engine['vmPolicy']['path']).read_text(encoding='utf8'))
active=Path(engine['primitivesSource']['path']);assert bind(active)==engine['primitivesSource']
text=active.read_text(encoding='utf8')
# Retain the proven direct-memory implementation, migrate only retired Java17
# OS entrypoints to the genuine Java25 interfaces. No SDK/VM structs are faked.
retired=['int os::vm_page_size()', 'int os::vm_allocation_granularity()',
    'char* os::pd_remap_memory(', 'void os::pd_free_memory(', 'bool os::dont_yield()',
    'const char* os::dll_file_extension()', 'void os::print_jni_name_prefix_on(',
    'void os::print_jni_name_suffix_on(', 'bool os::can_execute_large_page_memory()']
for signature in retired:
    function=helper.extract_function(text,signature);text=text.replace(function,'// Java25: retired OS interface '+signature+'\n',1)
function=helper.extract_function(text,'julong os::available_memory()')
text=text.replace(function,'''bool os::available_memory(physical_memory_size_type& value) {
  Ps4jvmMemoryReport r = {};
  if (ps4jvm_query_memory(&r) != 0 || !r.canaries_intact) return false;
  value = r.available_bytes; return true;
}
bool os::free_memory(physical_memory_size_type& value) {
  Ps4jvmMemoryReport r = {};
  if (ps4jvm_query_memory(&r) != 0 || r.free_code || !r.canaries_intact) return false;
  value = r.free_pages * r.page_bytes; return true;
}
bool os::used_memory(physical_memory_size_type& value) {
  Ps4jvmMemoryReport r = {};
  if (ps4jvm_query_memory(&r) != 0 || r.physical_code || !r.canaries_intact || r.available_bytes > r.physical_bytes) return false;
  value = r.physical_bytes - r.available_bytes; return true;
}''',1)
text=text.replace('Arguments::set_sysclasspath(modules, true);','Arguments::set_boot_class_path(modules, true);')
text=text.replace('Posix::set_minimum_stack_sizes()','os::set_minimum_stack_sizes()')
needle='  Bsd::set_page_size(vm_page_size());';assert text.count(needle)==1
text=text.replace(needle,'''  const size_t page = ps4j_page_size();
  guarantee(page && is_power_of_2(page), "Orbis page size unavailable");
  OSInfo::set_vm_page_size(page);
  OSInfo::set_vm_allocation_granularity(page);''')
text='#include "runtime/osInfo.hpp"\n#include "os_bsd.hpp"\n#include "os_posix.hpp"\n'+text
text=text.replace('Orbis base page: %d bytes','Orbis base page: %zu bytes')
primitives=out/'java25-hotspot-primitives.cpp';primitives.write_text(text,encoding='utf8')
oldcommand=next(r['command'] for r in policy['commands'] if '-c' in r['command'] and Path(r['command'][r['command'].index('-c')+1]).name=='zero-hotspot-primitives.cpp')
for i,word in enumerate(oldcommand[:-1]):
    if word=='-I':
        include=oldcommand[i+1]
        if 'openjdk17-bsd' not in include and 'openjdk-ps4' not in include:flags+=['-I',include]
for source in [threads,posix,primitives]:
    obj=out/(source.stem+'.o');row=run([*flags,'-c',source,'-o',obj],out,source.stem,240);row['source']=bind(source)
    if not row['exitCode']:row['object']=bind(obj)
    commands.append(row)
report('java25-orbis-platform-v5.json',dict(schema=1,status='real_Java25_platform_adapter_compile_not_executed_VM',activePrimitives=bind(active),retiredJava17Methods=retired,
    outputDirectory=str(out),commands=commands,threadPolicy=thread_policy,posixPolicy=posix_policy,
    linkedJvm=False,consoleTested=False,workingRuntimeChanged=False))
