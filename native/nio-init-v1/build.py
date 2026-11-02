"""Compile the actual pinned net/NIO initializers needed by buffer-pool MXBeans.

This deliberately does not register unported socket or file-channel operations.
IPv6 uses upstream's DONT_ENABLE_IPV6 build branch. IPv4/reuseport probes run
real POSIX socket operations; no network capability result is invented.
"""
from datetime import datetime, timezone
import hashlib, importlib.util, json, os, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
SOURCE = ROOT / '.deps/openjdk17-bsd'
SDK = ROOT / '.deps/openorbis-0.5.4'
LLVM = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
JDK = ROOT / '.deps/jdk-17.0.16+8'
PIN = '4393b4c31a406bdf46aea1c092c1828846a5b962'
NAMES = ['JNI_OnLoad_net', 'Java_sun_nio_ch_IOUtil_initIDs', 'Java_sun_nio_ch_IOUtil_iovMax',
         'Java_sun_nio_ch_IOUtil_fdVal', 'Java_sun_nio_ch_IOUtil_setfdVal',
         'Java_sun_nio_ch_FileChannelImpl_initIDs', 'Java_sun_nio_ch_FileChannelImpl_maxDirectTransferSize0']


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        sha = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha)


def main():
    target = ROOT / 'artifacts/nio-initializers-build-v1.json'
    assert not target.exists()
    out = Path('D:/PS4-Java-Builds/nio-initializers-v1') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    inputs, commands = {}, []

    def bind(path, expected=None):
        value = binding(path)
        if expected:
            assert value['sha256'] == expected['sha256'] and Path(expected['path']).resolve() == Path(value['path']), str(path)
            assert 'bytes' not in expected or value['bytes'] == expected['bytes'], str(path)
        inputs[value['path']] = value
        return value

    git = ['git', '-c', 'safe.directory=' + str(SOURCE), '-C', str(SOURCE)]
    tree = subprocess.check_output([*git, 'ls-tree', '-r', PIN], text=True)
    blobs = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2] for line in tree.splitlines()}

    def pinned(path):
        path = Path(path).resolve(); raw = path.read_bytes().replace(b'\r\n', b'\n')
        relative = path.relative_to(SOURCE).as_posix()
        assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blobs[relative], relative
        return bind(path)

    env = dict(os.environ); env['PATH'] = str(LLVM) + os.pathsep + env.get('PATH', '')
    for key in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'): env.pop(key, None)

    def run(command, name):
        command = list(map(str, command)); bind(command[0])
        result = subprocess.run(command, env=env, capture_output=True, text=True, errors='replace', timeout=180)
        log = out / (name + '.log'); log.write_text(result.stdout + result.stderr, encoding='utf-8')
        commands.append(dict(command=command, exitCode=result.returncode, log=bind(log)))
        assert result.returncode == 0, str(log)
        return result.stdout

    bind(__file__)
    helper = ROOT / 'native/openjdk/prepare-source.py'; bind(helper)
    spec = importlib.util.spec_from_file_location('nio_initializer_extract', helper)
    extract = importlib.util.module_from_spec(spec); spec.loader.exec_module(extract)
    module_path = ROOT / 'artifacts/java-management-image-v2.json'; bind(module_path)
    module = json.loads(module_path.read_text()); jmods = Path(module['javaBaseJmod']['path']).parent
    for row in (module['javaBaseJmod'], module['unsupportedJmod'], module['managementJmod']): bind(row['path'], row)
    staged = out / 'staged'; headers = out / 'headers'
    java_sources = []
    for name in ('sun/nio/ch/IOUtil.java', 'sun/nio/ch/FileChannelImpl.java', 'java/lang/Integer.java'):
        original = SOURCE / 'src/java.base/share/classes' / name; pinned(original)
        destination = staged / name; destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(original.read_bytes()); bind(destination); java_sources.append(destination)
    run([JDK / 'bin/javac.exe', '--system', 'none', '--module-path', jmods, '--add-modules', 'java.base',
         '--patch-module', 'java.base=' + str(staged), '-implicit:none', '-source', '17', '-target', '17',
         '-h', headers, '-d', out / 'header-classes', *java_sources], 'generate-pinned-channel-headers')
    for path in headers.glob('*.h'): bind(path)
    template = SOURCE / 'src/java.base/share/native/include/classfile_constants.h.template'
    config = SOURCE / 'make/conf/version-numbers.conf'; pinned(template); pinned(config)
    text = template.read_text()
    for suffix in ('MAJOR', 'MINOR'):
        value = re.search(r'^DEFAULT_VERSION_CLASSFILE_' + suffix + r'=(\d+)', config.read_text(), re.M).group(1)
        text = text.replace('@@VERSION_CLASSFILE_' + suffix + '@@', value)
    constants = headers / 'classfile_constants.h'; constants.write_text(text); bind(constants)
    shared = SOURCE / 'src/java.base/share/native/libnet/net_util.c'
    unix = SOURCE / 'src/java.base/unix/native/libnet/net_util_md.c'
    io = SOURCE / 'src/java.base/unix/native/libnio/ch/IOUtil.c'
    channel = SOURCE / 'src/java.base/unix/native/libnio/ch/FileChannelImpl.c'
    for path in (shared, unix, io, channel): pinned(path)
    def body(path, signature): return extract.extract_function(path.read_text(), signature)
    def notice(path): return path.read_text().split('*/', 1)[0] + '*/\n'
    functions = []
    def pick(path, signature, scope=None):
        value = extract.extract_function(scope if scope is not None else path.read_text(), signature)
        functions.append(dict(originalSource=binding(path), signature=signature, bodySha256=hashlib.sha256(value.encode()).hexdigest()))
        return value
    net = out / 'net_initializers.c'
    net_text = notice(shared) + '\n#include "net_util.h"\n#include <unistd.h>\n'
    net_text += 'static int IPv4_available, IPv6_available, REUSEPORT_available;\n'
    net_text += 'int IPv4_supported(void); int IPv6_supported(void); int reuseport_supported(void);\n'
    for name in ('ipv4_available', 'ipv6_available', 'reuseport_available'):
        net_text += pick(shared, 'JNIEXPORT jint JNICALL ' + name + '()') + '\n'
    net_text += 'JNIEXPORT jint JNICALL\n' + pick(shared, 'DEF_JNI_OnLoad(JavaVM *vm, void *reserved)') + '\n'
    net_text += pick(unix, 'jint  IPv4_supported()') + '\n'
    ipv6_scope = unix.read_text().split('#if defined(DONT_ENABLE_IPV6)', 1)[1].split('#else', 1)[0]
    net_text += pick(unix, 'jint  IPv6_supported()', ipv6_scope) + '\n'
    net_text += pick(unix, 'jint reuseport_supported()') + '\n' + pick(unix, 'void platformInit () {}') + '\n'
    net.write_text(net_text, encoding='utf-8'); bind(net)
    io_target = out / 'nio_initializers.c'
    io_text = notice(io) + '\n#include "jni.h"\n#include "jni_util.h"\n#include <unistd.h>\n#include "sun_nio_ch_IOUtil.h"\n'
    io_text += 'static jfieldID fd_fdID;\nvoid setfdval(JNIEnv*,jobject,jint);\n'
    for result, name in [('void', 'initIDs'), ('jint', 'iovMax'), ('jint', 'fdVal'), ('void', 'setfdVal')]:
        io_text += pick(io, 'JNIEXPORT ' + result + ' JNICALL\nJava_sun_nio_ch_IOUtil_' + name) + '\n'
    io_text += pick(io, 'void\nsetfdval(JNIEnv *env, jobject fdo, jint val)') + '\n'
    io_target.write_text(io_text, encoding='utf-8'); bind(io_target)
    channel_target = out / 'file_channel_initializers.c'
    channel_text = notice(channel) + '\n#include "jni.h"\n#include <unistd.h>\n#include "java_lang_Integer.h"\n#include "sun_nio_ch_FileChannelImpl.h"\n'
    channel_text += 'static jfieldID chan_fd;\nlong ps4java_channel_sysconf(int);\n#define sysconf ps4java_channel_sysconf\n'
    for result, name in [('jlong', 'initIDs'), ('jint', 'maxDirectTransferSize0')]:
        channel_text += pick(channel, 'JNIEXPORT ' + result + ' JNICALL\nJava_sun_nio_ch_FileChannelImpl_' + name) + '\n'
    channel_target.write_text(channel_text, encoding='utf-8'); bind(channel_target)
    adapter = HERE / 'channel_page.c'; bind(adapter)
    includes = [headers, ROOT / 'native/ps4', *[SOURCE / path for path in (
        'src/java.base/share/native/include', 'src/java.base/unix/native/include',
        'src/hotspot/share/include', 'src/hotspot/os/posix/include',
        'src/java.base/share/native/libjava', 'src/java.base/unix/native/libjava',
        'src/java.base/share/native/libnet', 'src/java.base/unix/native/libnet')]]
    flags = ['--target=x86_64-pc-freebsd12-elf', '-std=c11', '-O2', '-g', '-fPIC', '-ffunction-sections', '-fdata-sections',
             '-fno-stack-protector', '-D_GNU_SOURCE=1', '-D_ALLBSD_SOURCE=1', '-DSTATIC_BUILD=1',
             '-DDONT_ENABLE_IPV6=1', '-DLIBRARY_NAME=net', '-isysroot', SDK, '-isystem', SDK / 'include']
    for directory in includes: flags += ['-I', directory]
    units = []
    for source in (net, io_target, channel_target, adapter):
        obj = out / (source.stem + '.o')
        run([LLVM / 'clang.exe', *flags, '-H', '-c', source, '-o', obj], 'compile-' + source.stem)
        log_text = Path(commands[-1]['log']['path']).read_text()
        for line in log_text.splitlines():
            match = re.fullmatch(r'\.+ (.+)', line)
            if match:
                path = Path(match[1])
                if path.is_relative_to(SOURCE): pinned(path)
                else: bind(path)
        units.append(dict(source=binding(source), object=bind(obj), command=commands[-1]['command']))
    archive = out / 'libnio-net-initializers-orbis.a'
    run([LLVM / 'llvm-ar.exe', 'rcs', archive, *[unit['object']['path'] for unit in units]], 'archive-initializers'); bind(archive)
    symbols = run([LLVM / 'llvm-nm.exe', '--defined-only', '--extern-only', archive], 'initializer-defined-symbols')
    actual = {line.split()[-1] for line in symbols.splitlines() if len(line.split()) >= 3}
    assert set(NAMES) <= actual
    jni = {name for name in actual if name.startswith(('Java_', 'JNI_OnLoad_'))}
    assert jni == set(NAMES) | {'JNI_OnLoad_dynamic_net'}, jni
    report = dict(schema=1, status='compiled_actual_pinned_net_nio_initializers', sourceCommit=PIN,
                  outputDirectory=str(out), archive=binding(archive), units=units, upstreamFunctions=functions,
                  nativeBindings=NAMES, bindingCount=7, ipv6AvailablePolicy='upstream DONT_ENABLE_IPV6 branch',
                  ipv4AndReuseportProbes='upstream real POSIX socket/setsockopt/close bodies',
                  fileChannelPageAdapter='existing ps4j_page_size runtime backend; no hard-coded allocation size',
                  commands=commands, inputs=list(inputs.values()), consoleTested=False, nativePlay=False,
                  scope='Only net library initialization/capability probes and six NIO native initialization/descriptor methods. No Java socket, DNS, channel I/O, file mapping or TLS claim. Register exact seven exports after reference checks.')
    target.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    (out / 'report.json').write_bytes(target.read_bytes())
    print(json.dumps(dict(status=report['status'], bindings=7, report=str(target))))


if __name__ == '__main__': main()
