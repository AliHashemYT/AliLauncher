"""Extend host build-tool OS enum for BSD without relabeling the target Linux.

These two classes are build tools only and MUST NOT enter the Orbis image.
PlatformProps describes Windows here, preserving the host's actual native IO.
The image independently compiles its own genuine BSD PlatformProps.
"""
from common import *
def prepare(run,execute):
    src=run/'host-bsd-enum-src';dest=run/'host-bsd-enum';package=src/'jdk/internal/util';package.mkdir(parents=True)
    os_file=SOURCE/'src/java.base/share/classes/jdk/internal/util/OperatingSystem.java'
    (package/'OperatingSystem.java').write_bytes(os_file.read_bytes())
    text=(SOURCE/'src/java.base/share/classes/jdk/internal/util/PlatformProps.java.template').read_text(encoding='utf8')
    for key,value in dict(OPENJDK_TARGET_OS='windows',OPENJDK_TARGET_CPU='x64',OPENJDK_TARGET_CPU_BITS='64',OPENJDK_TARGET_CPU_ENDIAN='little').items():text=text.replace('@@'+key+'@@',value)
    assert '@@' not in text;(package/'PlatformProps.java').write_text(text,encoding='utf8')
    execute('compile-host-BSD-enum-support',[JDK/'javac.exe','--patch-module','java.base='+str(src),'-d',dest,*package.glob('*.java')])
    check=run/'HostPlatformCheck.java';check.write_text('import jdk.internal.util.OperatingSystem; class HostPlatformCheck { public static void main(String[] a){if(OperatingSystem.current()!=OperatingSystem.WINDOWS||OperatingSystem.valueOf("BSD")==null)throw new AssertionError();System.out.println("HOST_WINDOWS_PRESERVED_BSD_TARGET_ACCEPTED");}}',encoding='utf8')
    execute('compile-host-platform-check',[JDK/'javac.exe','--patch-module','java.base='+str(dest),'--add-exports','java.base/jdk.internal.util=ALL-UNNAMED','-d',run/'tools',check])
    execute('verify-host-platform-unchanged',[JDK/'java.exe','--patch-module','java.base='+str(dest),'--add-exports','java.base/jdk.internal.util=ALL-UNNAMED','-cp',run/'tools','HostPlatformCheck'])
    return dest
