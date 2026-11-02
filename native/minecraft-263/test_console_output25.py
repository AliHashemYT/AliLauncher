"""Exercise real capture code on PC; original libjava IO is injected here."""
from common import *
out=output('java25-console-output-reference');commands=[]
flags=['-std=c++17','-O2','-static','-pthread','-I',JDK.parent/'include','-I',JDK.parent/'include/win32',
    '-I',SOURCE/'src/java.base/unix/native/libjava','-I',SOURCE/'src/java.base/share/native/libjava',
    '-I',SOURCE/'src/hotspot/share/include','-I',SOURCE/'src/hotspot/os/windows/include']
exe=out/'capture.exe'
for label,c in [('compile',[LLVM/'clang++.exe',*flags,HERE/'console_output_reference.cpp',HERE/'java25_console_output.cpp','-o',exe]),
    ('execute',[exe,out/'java.log'])]:
    r=run(c,out,label);commands.append(r);assert not r['exitCode'],r['log']['path']
log=Path(commands[-1]['log']['path']).read_text(encoding='utf8');assert 'CONSOLE_CAPTURE_REFERENCE_OK' in log
report('java25-console-output-reference-v1.json',dict(schema=1,status='PC_actual_bounded_capture_code_passed_injected_original_IO',
    outputDirectory=str(out),commands=commands,source=bind(HERE/'java25_console_output.cpp'),test=bind(HERE/'console_output_reference.cpp'),
    originalResultAndErrnoPreserved=True,nonConsoleWritesExcluded=True,quotaBytes=1048576,physicalPs4Tested=False))
