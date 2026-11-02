"""Resolve Java17-to-25 moved definitions; do not allow duplicate symbols."""
from common import *
import importlib.util
spec=importlib.util.spec_from_file_location('jdk_port_helpers',ROOT/'native/openjdk/prepare-source.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
base=json.loads((ROOT/'artifacts/java25-orbis-core-v2.json').read_text(encoding='utf8'))
platform=json.loads((ROOT/'artifacts/java25-orbis-platform-v5.json').read_text(encoding='utf8'))
out=output('java25-orbis-core-link');rows=list(base['units']);commands=[]
primitives=platform['commands'][2];posix=next(x for x in rows if Path(x['source']['path']).name=='os_posix.cpp')
primitives_text=Path(primitives['source']['path']).read_text(encoding='utf8')
posix_text=Path(posix['source']['path']).read_text(encoding='utf8')
generic_names=['jlong os::elapsed_counter()', 'jlong os::elapsed_frequency()', 'double os::elapsedTime()',
    'int os::create_binary_file(', 'bool os::seek_to_file_offset(', 'struct tm* os::localtime_pd(',
    'bool os::local_time_string(', 'bool os::getTimesSecs(', 'bool os::have_special_privileges()',
    'void os::pause()', 'extern "C" void breakpoint()', 'void os::breakpoint()']
for name in generic_names:
    if name not in primitives_text:
        # Match only the actual return type in the already-compiled adapter.
        import re
        token=name[name.index('os::'):].split('(')[0] if 'os::' in name else name
        candidates=re.findall(r'^([^\n]*\b'+re.escape(token)+r'\([^\n]*)',primitives_text,re.M)
        assert len(candidates)==1,(name,candidates);name=candidates[0].split('{')[0].strip()
    function=h.extract_function(primitives_text,name);primitives_text=primitives_text.replace(function,'// Java25 uses its generic POSIX implementation here.\n',1)
# Retain the proven Orbis file mappings/yield; remove the new generic duplicates.
for name in ['char* os::pd_map_memory(', 'bool os::pd_unmap_memory(', 'void os::naked_yield()']:
    function=h.extract_function(posix_text,name);posix_text=posix_text.replace(function,'// Implemented by the native Orbis adapter.\n',1)
os_row=next(x for x in rows if Path(x['source']['path']).name=='os.cpp')
os_text=Path(os_row['source']['path']).read_text(encoding='utf8')
function=h.extract_function(os_text,'bool os::used_memory(')
os_text=os_text.replace(function,'// Orbis propagates failed native memory queries, rather than reporting a guessed value.\n',1)
updates=[]
for row,text,name in [(primitives,primitives_text,'java25-hotspot-primitives.cpp'),(posix,posix_text,'os_posix.cpp'),(os_row,os_text,'os.cpp')]:
    source=out/name;source.write_text(text,encoding='utf8');obj=out/(source.stem+'.o');cmd=list(row['command'])
    cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(obj);new=run(cmd,out,source.stem,240)
    new.update(source=bind(source),priorSource=row['source']);assert not new['exitCode'],new['log']['path'];new['object']=bind(obj);updates.append(new)
    if row is not primitives:rows[rows.index(row)]=new
objects=[r['object'] for r in rows]+[updates[0]['object']]
rsp=out/'archive.rsp';rsp.write_text('\n'.join('"'+x['path'].replace('\\','/')+'"' for x in objects),encoding='utf8')
archive=out/'libhotspot25-orbis-core.a';r=run([LLVM/'llvm-ar.exe','rcs',archive,'@'+str(rsp)],out,'archive-core');commands.append(r);assert not r['exitCode']
combined=out/'hotspot25-combined.o';r=run([LLVM/'ld.lld.exe','-m','elf_x86_64','-r','--whole-archive',archive,'--no-whole-archive','-o',combined],out,'coalesce-all-JDK25-definitions',600);commands.append(r)
symbols=None
if not r['exitCode']:
    r=run([LLVM/'llvm-nm.exe','-u',combined],out,'remaining-native-symbols');commands.append(r);symbols=r['log']
report('java25-orbis-core-v3.json',dict(schema=1,status='JDK25_core_relocatable_link_not_runnable_VM',outputDirectory=str(out),
    baseline=bind(ROOT/'artifacts/java25-orbis-core-v2.json'),units=rows,updatedPlatformUnits=updates,commands=commands,
    archive=bind(archive),combined=bind(combined) if combined.exists() else None,unresolvedNativeSymbols=symbols,
    duplicateDefinitionsAllowed=False,java17VmObjectsReused=0,linkedRunnableJvm=False,consoleJava25Executed=False,
    java25ClassLibraryPorted=False,minecraft263Executed=False))
