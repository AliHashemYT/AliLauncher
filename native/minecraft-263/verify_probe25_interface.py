"""Check the real major69 class descriptors against the actual native caller."""
from common import *
build=json.loads((ROOT/'artifacts/java25-console-smoke-build-v5.json').read_text(encoding='utf8'))
out=output('java25-probe-interface')
r=run([JDK/'javap.exe','-private','-s','-classpath',build['jar']['path'],'Native25Smoke'],out,'actual-classfile-descriptors')
assert not r['exitCode'];text=Path(r['log']['path']).read_text(encoding='utf8')
for signature,descriptor in [('long run(boolean)','(Z)J'),('int arithmetic(int)','(I)I'),('void stage(int)','(I)V'),('int compiledStatus()','()I')]:
    assert signature in text and 'descriptor: '+descriptor in text
native=(HERE/'java25_main.cpp').read_text(encoding='utf8')
assert 'GetStaticMethodID(c,"run","(Z)J")' in native and 'CallStaticLongMethod(c,run,ALI25_REQUIRE_C1?JNI_TRUE:JNI_FALSE)' in native
assert 'if(!ALI25_REQUIRE_C1)options[count++].optionString=const_cast<char*>("-Xint")' in native
assert 'sceSystemServiceLoadExec("/app0/java25-c1.bin",nullptr)' in native
for mode,value in [('interpreter',0),('c1',1)]:
    c=next(x['command'] for x in build['commands'] if '-DALI25_REQUIRE_C1='+str(value) in x['command'])
    assert str(HERE/'java25_main.cpp') in c and build['modeObjects'][mode]['path'] in c
report('java25-probe-interface-v3.json',dict(schema=1,status='PC_actual_classfile_descriptors_and_native_compile_modes_checked',
    build=bind(ROOT/'artifacts/java25-console-smoke-build-v5.json'),descriptors=r['log'],
    Java25ProbeExecuted=False,OrbisHandoffExecuted=False,physicalConsoleTested=False))
