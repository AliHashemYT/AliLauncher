"""AliLauncher by AliHashemYT. 2.63: game25.bin, the version-generic Java 25 + SDL3 game process.

Relinked from the 2.62 game263 link (same JVM, SDL3, Vulkan/RADV, LWJGL natives, network fixes), with:
- game-main.o from a copy of the 2.62 game_main.cpp. The 70 Mojang/package hashes baked into game263 become:
  the 15 package rows (/app0 runtime + Orbis LWJGL jars) compiled in, plus /app0/game25/boot.jar, and every
  Mojang file named by the install receipt the launcher wrote (versions/<v>/game25-receipt.ini, checked by
  receipt25.hpp) hashed again before Java starts. The classpath comes from the receipt.
  Logs, temp files and the return notice live under /data/ps4java/port25.
- transaction25.o: the instance's own version must equal its port25-instance.ini marker.
- game-graphics.o: same source, SDL logs under port25.
- /app0/game25/boot.jar: the 2.54 boot jar with a generic Game263 entry, JnaBootstrapFix (26.4+ loadJNA) and a
  NetworkStartup247 that works with authlib 13 (26.4 dropped unauthenticated(Proxy)); the unused
  NetworkStartup245 is left out. Every reference in the jar is link-checked against each listed version.
- shaderc-scope.o: the Orbis 'shaderc' name table plus the SPIRV-Tools names LWJGL's SPV binding resolves
  (26.4 validates every SPIR-V module through it; the code was already linked, only the lookup was missing).
game263.bin is not touched; it stays the 26.3 process.
"""
from pathlib import Path
import hashlib
import json
import re
import runpy
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent / 'mega254/build_games.py'))
receipt, swap, edit_once = helpers['receipt'], helpers['swap'], helpers['edit_once']
JDK25 = ROOT / '.deps/jdk25-host/jdk-25.0.1+8/bin'
ORBIS_JARS = ['/app0/game263/lwjgl-orbis-game-3.4.3.jar', '/app0/game263/lwjgl-openal-orbis-game-3.4.3.jar',
              '/app0/game263/lwjgl-opengl-orbis-game-3.4.3.jar', '/app0/game263/lwjgl-vma-orbis-game-3.4.3.jar',
              '/app0/game263/lwjgl-vulkan-orbis-3.4.3.jar']
ZIP_TIME = (2026, 12, 13, 0, 0, 0)
VERSIONS = ['26.4']
sys.path.insert(0, str(ROOT / 'tools/versions'))
import importlib.util as _u
_spec = _u.spec_from_file_location('versions_common', ROOT / 'tools/versions/common.py')
_vc = _u.module_from_spec(_spec); _spec.loader.exec_module(_vc)
CACHE = _vc.CACHE
PROVIDERS = Path(r'G:/OrbisCraft-Builds/minecraft263-providers/run-20261102T192440586197Z')
CHANGED = {'org/alilauncher/port263/Game263.class', 'org/alilauncher/port263/NetworkStartup247.class'}
DROPPED = {'org/alilauncher/port263/NetworkStartup245.class'}


def checked(cmd, out, label, cwd=None):
    row = run(cmd, out, label, cwd=cwd)
    assert not row['exitCode'], row['log']['path']
    return row


def boot_jar(out, base_jar, steps):
    """Base 2.54 boot.jar classes + the two new classes, written in a fixed order with fixed times."""
    classes = out / 'boot25-classes'
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir()
    with zipfile.ZipFile(base_jar) as z:
        names = z.namelist()
        assert 'org/alilauncher/port263/Game263.class' in names and 'org/alilauncher/port263/TransientBufferFix.class' in names
        z.extractall(classes)
    for name in DROPPED:
        (classes / name).unlink()
    sources = ('Game263.java', 'JnaBootstrapFix.java', 'NetworkStartup247.java')
    for src in sources:
        shutil.copyfile(HERE / 'game25' / src, out / src)
    authlib = CACHE / 'libraries/com/mojang/authlib/13.0.85/authlib-13.0.85.jar'
    steps.append(checked([JDK25 / 'javac.exe', '--release', '25', '-encoding', 'UTF-8', '-cp', f'{classes};{authlib}', '-d', classes,
                          *[out / s for s in sources]], out, 'compile-boot25'))
    jar = out / 'boot25.jar'
    entries = sorted(p.relative_to(classes).as_posix() for p in classes.rglob('*') if p.is_file())
    assert set(n for n in names if not n.endswith('/')) - DROPPED <= set(entries) and not DROPPED & set(entries)
    assert 'org/alilauncher/port263/JnaBootstrapFix.class' in entries
    with zipfile.ZipFile(jar, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in entries:
            info = zipfile.ZipInfo(name, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, (classes / name).read_bytes())
    # Everything except the two changed/new classes is byte-identical to the 26.3 boot jar.
    with zipfile.ZipFile(base_jar) as a, zipfile.ZipFile(jar) as b:
        for name in names:
            if not name.endswith('/') and name not in CHANGED | DROPPED:
                assert a.read(name) == b.read(name), name
    # Every class/field/method reference must link against each listed version's real classpath.
    for version in VERSIONS:
        steps.append(checked([sys.executable, ROOT / 'tools/versions/boot_link_check.py', jar, version], out, 'boot-link-check-' + version))
    return jar


def shaderc_scope(out, steps, providers_cmd):
    """The 2.50 shaderc name table + every name the listed versions' SPV$Functions resolves."""
    base = (PROVIDERS / 'shaderc-scope.c').read_text(encoding='utf8')
    names = set(re.findall(r'__asm__\("([A-Za-z_][A-Za-z0-9_]*)"\)', base))
    assert len(names) == 45 and all(n.startswith('shaderc_') for n in names)
    exports = set(re.findall(r'^([A-Za-z_][A-Za-z0-9_]*) T ', (PROVIDERS / 'shaderc-libshaderc_combined-exports.log').read_text(), re.M))
    added = set()
    for version in VERSIONS:
        meta = json.loads((CACHE / f'versions/{version}/{version}.json').read_text())
        lib = next(l for l in meta['libraries'] if l['name'].startswith('org.lwjgl:lwjgl-shaderc:') and l['name'].count(':') == 2)
        with zipfile.ZipFile(CACHE / 'libraries' / lib['downloads']['artifact']['path']) as z:
            text = z.read('org/lwjgl/util/shaderc/SPV$Functions.class')
        added |= {s.decode() for s in re.findall(rb'spv[A-Z][A-Za-z0-9_]*', text)}
    assert len(added) >= 55 and added <= exports, sorted(added - exports)
    rows = sorted(names | added, key=lambda n: n.encode())
    src = out / 'shaderc-scope.c'
    src.write_text('/* AliLauncher real upstream symbol table; no fabricated addresses. 2.63: + SPIRV-Tools (LWJGL SPV). */\n'
                   '#include <stdint.h>\n#include <string.h>\n'
                   + ''.join(f'extern void f{i}(void) __asm__("{n}");\n' for i, n in enumerate(rows))
                   + 'static const struct{const char*name;void(*p)(void);}rows[]={\n'
                   + ''.join(f'{{"{n}",f{i}}},\n' for i, n in enumerate(rows)) + '};\n'
                   + base[base.index('uintptr_t ali263_find_shaderc_symbol'):], encoding='utf8')
    cmd = list(providers_cmd)
    cmd[cmd.index('-c') + 1] = str(src)
    cmd[cmd.index('-o') + 1] = str(out / 'shaderc-scope.o')
    steps.append(checked(cmd, out, 'compile-shaderc-scope-263'))
    return out / 'shaderc-scope.o', sorted(added)


def identity_header(base_text, base_id, identity, boot):
    """Keep the package rows of the 2.62 table; replace the boot jar row; drop every Mojang row."""
    rows = re.findall(r'^\{"([^"]+)",(\d+)ULL,"([0-9a-f]{64})"\},$', base_text, re.M)
    assert len(rows) == 70, len(rows)
    package = [r for r in rows if r[0].startswith('/app0/')]
    assert len(package) == 16 and package[0][0] == '/app0/jre25/lib/modules' and package[1][0] == '/app0/game263/boot.jar'
    assert sorted(r[0] for r in package if r[0].startswith('/app0/game263/lwjgl')) == sorted(ORBIS_JARS)
    package[1] = ('/app0/game25/boot.jar', str(boot['bytes']), boot['sha256'])
    head = base_text[:base_text.index('static const GameInput game_inputs[]={')]
    assert head.count(base_id) == 1
    body = ''.join(f'{{"{p}",{b}ULL,"{s}"}},\n' for p, b, s in package)
    orbis = ''.join(f'"{p}",' for p in ORBIS_JARS)
    return (head.replace(base_id, identity) + 'static const GameInput game_inputs[]={\n' + body + '};\n'
            + f'static const char* const ali25_orbis_jars[]={{{orbis}}};\n')


MAIN_LOADER = r'''
#include "receipt25.hpp"
extern "C" const char* ali25_selected_version();
namespace {
Receipt25 ali25_receipt;
char ali25_classpath_option[64*1024];char ali25_version_option[96];char ali25_index_option[96];
/* Read versions/<v>/game25-receipt.ini (bounded, regular file) and build the class path option. */
int ali25_load_receipt(){
    const char* version=ali25_selected_version();if(!version||!*version)return EINVAL;
    char path[200];int n=snprintf(path,sizeof(path),"/data/ps4java/port25/content/versions/%s/game25-receipt.ini",version);
    if(n<=0||size_t(n)>=sizeof(path))return ENAMETOOLONG;
    int fd=open(path,O_RDONLY);if(fd<0)return errno>0?errno:EIO;
    struct stat st={};if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<=0||st.st_size>256*1024){close(fd);return EPROTO;}
    static char text[256*1024+1];size_t got=0;
    while(got<size_t(st.st_size)){ssize_t r=read(fd,text+got,size_t(st.st_size)-got);if(r<0&&errno==EINTR)continue;if(r<=0){close(fd);return EIO;}got+=size_t(r);}
    char extra;if(read(fd,&extra,1)!=0){close(fd);return EPROTO;}
    close(fd);text[got]=0;if(strlen(text)!=got)return EPROTO;
    int code=ali25_parse_receipt(text,version,ali25_orbis_jars,sizeof(ali25_orbis_jars)/sizeof(ali25_orbis_jars[0]),ali25_receipt);if(code)return code;
    size_t used=size_t(snprintf(ali25_classpath_option,sizeof(ali25_classpath_option),"-Djava.class.path=/app0/game25/boot.jar"));
    for(const auto& entry:ali25_receipt.classpath){if(used+1+entry.size()>=sizeof(ali25_classpath_option))return E2BIG;ali25_classpath_option[used++]=':';memcpy(ali25_classpath_option+used,entry.data(),entry.size());used+=entry.size();ali25_classpath_option[used]=0;}
    snprintf(ali25_version_option,sizeof(ali25_version_option),"-Dalilauncher.game25.version=%s",ali25_receipt.version.c_str());
    snprintf(ali25_index_option,sizeof(ali25_index_option),"-Dalilauncher.game25.assetIndex=%s",ali25_receipt.assetIndex.c_str());
    return 0;
}
}
'''


def game_main(text):
    t = text
    t = edit_once(t, '// AliLauncher by AliHashemYT. Actual Minecraft26.3 Java25/C1 process; isolated game data.',
                  '// AliLauncher by AliHashemYT. 2.63 game25.bin: any SDL3-era release on Java25/C1, from its install receipt.')
    cp = re.search(r'"-Djava\.class\.path=[^"]*",', t)
    assert cp and t.count('-Djava.class.path=') == 1
    t = t[:cp.start()] + 'ali25_classpath_option,ali25_version_option,ali25_index_option,' + t[cp.end():]
    t = edit_once(t, '#include "early.h"\n', '#include "early.h"\n' + MAIN_LOADER)
    t = edit_once(t, 'code=ps4java_entry_file_hash("/app0/game263/boot.jar",ALI25_JAR_BYTES,ALI25_JAR_SHA,&observed);',
                  'code=ps4java_entry_file_hash("/app0/game25/boot.jar",ALI25_JAR_BYTES,ALI25_JAR_SHA,&observed);')
    old = '{unsigned index=0;for(const auto& input:game_inputs){code=ps4java_entry_file_hash(input.path,input.bytes,input.sha,&observed);if(code){event("real-game-input-index",int(index));event("real-game-input-hash-failed",code);goto done;}++index;}}'
    t = edit_once(t, old, old + '\n    code=ali25_load_receipt();event("game25-receipt",code);if(code)goto done;'
                  '\n    {unsigned index=0;for(const auto& input:ali25_receipt.inputs){code=ps4java_entry_file_hash(input.path.c_str(),input.bytes,input.sha.c_str(),&observed);'
                  'if(code){event("game25-input-index",int(index));event("game25-input-hash-failed",code);goto done;}++index;}event("game25-inputs-hashed",int(index));}')
    t = edit_once(t, '"/data/ps4java/port263/runtime25/tmp",ali263_game_directory()', '"/data/ps4java/port25/runtime25/tmp",ali263_game_directory()')
    t = edit_once(t, 'errno=0;code=JDK_Canonicalize("/app0/game263/boot.jar",', 'errno=0;code=JDK_Canonicalize("/app0/game25/boot.jar",')
    t = edit_once(t, 'const char* strings[]={', 'const char* strings[]={')
    t = edit_once(t, 'for(auto s:strings)options[count++].optionString=const_cast<char*>(s);',
                  'for(auto s:strings)options[count++].optionString=const_cast<char*>(s);')
    t = edit_once(t, 'mkdir("/data/ps4java",0700);mkdir("/data/ps4java/port263",0700);mkdir("/data/ps4java/port263/runtime25",0700);mkdir("/data/ps4java/port263/runtime25/tmp",0700);',
                  'mkdir("/data/ps4java",0700);mkdir("/data/ps4java/port25",0700);mkdir("/data/ps4java/port25/runtime25",0700);mkdir("/data/ps4java/port25/runtime25/tmp",0700);')
    t = edit_once(t, '"/data/ps4java/port263/j25-%llu"', '"/data/ps4java/port25/j25-%llu"')
    t = edit_once(t, 'lc_atomic("/data/ps4java/port263/last-game-error.ini",notice)', 'lc_atomic("/data/ps4java/port25/last-game-error.ini",notice)')
    assert 'port263' not in t.replace('org_alilauncher_port263', '').replace('org/alilauncher/port263', '').replace('port263/content/assets', ''), 'port263 path left'
    assert '/app0/game263/boot.jar' not in t and '26.3' not in t
    return t


def notice(text):
    out, n = re.subn(r'"Minecraft 26\.3 ([^"]*)",', r'"Minecraft %s \1",ali25_selected_version(),', text)
    assert n == 2 and '26.3' not in out, n
    return 'extern "C" const char* ali25_selected_version();\n' + out


def main():
    out = output('minecraft-game25-263')
    print(out, flush=True)
    steps = []
    base = receipt('minecraft263-game262.json')
    assert bind(base['executable']['path']) == base['executable']
    base_out = Path(base['outputDirectory'])
    cmds = {Path(c['log']['path']).stem: c['command'] for c in base['commands']}
    link = list(cmds['link-game263'])

    # 1. boot25.jar from the jar game263 hashes as /app0/game263/boot.jar.
    base_boot = Path(next(r['file']['path'] for r in base['preflight'] if r['target'] == '/app0/game263/boot.jar'))
    boot = boot_jar(out, base_boot, steps)
    boot_row = bind(boot)

    # 2. Headers: identity, early (port25 log), notice (version-neutral), the receipt parser.
    identity = 'alilauncher-game25-v263-' + hashlib.sha256(
        boot.read_bytes() + (HERE / 'receipt25.hpp').read_bytes() + (HERE / 'transaction25.cpp').read_bytes()
        + (HERE / 'build_game25.py').read_bytes()).hexdigest()[:16]
    ident_text = (base_out / 'java25_identity.h').read_text(encoding='utf8')
    (out / 'java25_identity.h').write_text(identity_header(ident_text, base['buildId'], identity, boot_row), encoding='utf8')
    early = (base_out / 'early.h').read_text(encoding='utf8')
    early = edit_once(early, 'mkdir("/data/ps4java/port263",0700);', 'mkdir("/data/ps4java/port25",0700);')
    early = edit_once(early, '"/data/ps4java/port263/j25-%llu-native-startup.jsonl"', '"/data/ps4java/port25/j25-%llu-native-startup.jsonl"')
    (out / 'early.h').write_text(early, encoding='utf8')
    sdl_id = (base_out / 'sdl_probe_identity.h').read_text(encoding='utf8')
    assert sdl_id.count(base['buildId']) == 1
    (out / 'sdl_probe_identity.h').write_text(sdl_id.replace(base['buildId'], identity), encoding='utf8')
    notice_src = HERE.parent / 'minecraft-263/game240/startup_notice.h'
    (out / 'startup_notice.h').write_text(notice(notice_src.read_text(encoding='utf8')), encoding='utf8')
    shutil.copyfile(HERE / 'receipt25.hpp', out / 'receipt25.hpp')

    # 3. Sources.
    (out / 'game_main.cpp').write_text(game_main((base_out / 'game_main.cpp').read_text(encoding='utf8')), encoding='utf8')
    g = (base_out / 'game-graphics.c').read_text(encoding='utf8')
    g = edit_once(g, '"/data/ps4java/port263/sdl-%llu"', '"/data/ps4java/port25/sdl-%llu"')
    (out / 'game-graphics.c').write_text(g, encoding='utf8')

    # 4. Compile with the 2.62 commands (out dir first on the include path, so these headers win).
    for label, src, obj in (('compile-game-main', 'game_main.cpp', 'game-main.o'), ('compile-game-graphics', 'game-graphics.c', 'game-graphics.o')):
        cmd = [a.replace(str(base_out), str(out)) for a in cmds[label]]
        assert cmd[cmd.index('-I') + 1] == str(out)
        if label == 'compile-game-main':
            swap(cmd, '-DALI25_MODULE_PATH="/app0/game263.bin"', '-DALI25_MODULE_PATH="/app0/game25.bin"')
        steps.append(checked(cmd, out, label + '-25'))
        swap(link, cmds[label][cmds[label].index('-o') + 1], out / obj)
    # The 2.62 compile includes startup_notice.h from game240; make sure the copy here won.
    mcmd = [a.replace(str(base_out), str(out)) for a in cmds['compile-game-main']]
    swap(mcmd, '-DALI25_MODULE_PATH="/app0/game263.bin"', '-DALI25_MODULE_PATH="/app0/game25.bin"')
    o = mcmd.index('-o'); del mcmd[o:o + 2]
    mcmd[mcmd.index('-c')] = '-M'
    dep = checked(mcmd, out, 'game-main-headers')
    deps = Path(dep['log']['path']).read_text(errors='replace').replace('\\\n', ' ')
    for header in ('startup_notice.h', 'java25_identity.h', 'early.h', 'receipt25.hpp'):
        hits = [d for d in deps.split() if d.replace('\\', '/').endswith('/' + header)]
        assert len(hits) == 1 and Path(hits[0]).parent == out, (header, hits)

    # 5. transaction25.o with the dev238 transaction compile command.
    dev238 = json.loads((ROOT / 'artifacts/alilauncher-dev238-build-v1.json').read_text(encoding='utf8'))
    tcmd = None
    def walk(o):
        nonlocal tcmd
        if isinstance(o, dict):
            for v in o.values():
                if isinstance(v, list) and v and isinstance(v[0], str) and any(a.endswith('game236\\transaction.cpp') for a in v):
                    tcmd = list(v)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(dev238)
    old_tobj = tcmd[tcmd.index('-o') + 1]
    shutil.copyfile(HERE / 'transaction25.cpp', out / 'transaction25.cpp')
    swap(tcmd, tcmd[tcmd.index('-c') + 1], out / 'transaction25.cpp')
    swap(tcmd, old_tobj, out / 'transaction25.o')
    steps.append(checked(tcmd, out, 'compile-transaction25'))
    swap(link, old_tobj, out / 'transaction25.o')

    # 5b. shaderc scope with the SPIRV-Tools names; then the scope scan must find nothing missing.
    prov = json.loads((ROOT / 'artifacts/minecraft263-providers-v1.json').read_text(encoding='utf8'))
    pcmd = None
    def find(o):
        nonlocal pcmd
        if isinstance(o, dict):
            for v in o.values():
                if isinstance(v, list) and v and isinstance(v[0], str) and any(a.endswith('shaderc-scope.c') for a in v):
                    pcmd = v
                find(v)
        elif isinstance(o, list):
            for v in o:
                find(v)
    find(prov)
    scope_obj, spv_names = shaderc_scope(out, steps, pcmd)
    swap(link, str(PROVIDERS / 'shaderc-scope.o'), scope_obj)
    scan = checked([sys.executable, ROOT / 'tools/versions/native_scope_scan.py', *VERSIONS, '--extra',
                    'lwjgl-shaderc=' + str(out / 'shaderc-scope.c')], out, 'native-scope-scan')
    counts = json.loads(Path(scan['log']['path']).read_text().strip().splitlines()[-1])
    assert all(n == 0 for v in counts.values() for n in v.values()), counts

    # 6. Link.
    elf = out / 'game25.elf'
    swap(link, base['executable']['path'], elf)
    steps.append(checked(link, out, 'link-game25'))
    data = elf.read_bytes()
    assert identity.encode() in data and base['buildId'].encode() not in data
    for gone in (b'/data/ps4java/port263/j25-', b'/data/ps4java/port263/last-game-error.ini', b'/data/ps4java/port263/runtime25',
                 b'/data/ps4java/port263/sdl-', b'port263-instance.ini', b'/app0/game263/boot.jar',
                 b'/data/ps4java/port263/content/versions/26.3/client.jar', b'Minecraft 26.3', b'/app0/game263.bin'):
        assert gone not in data, gone
    for need in (b'/app0/game25/boot.jar', b'/app0/game25.bin', b'port25-instance.ini', b'game25-receipt.ini',
                 b'/data/ps4java/port25/last-game-error.ini', b'-Dalilauncher.game25.version=%s'):
        assert need in data, need
    nm = Path(checked([LLVM / 'llvm-nm.exe', '--defined-only', elf], out, 'final-symbols')['log']['path']).read_text()
    for name in ('ali263_select_transaction', 'ali263_game_directory', 'ali263_finish_transaction', 'ali263_transaction_phase',
                 'ali25_selected_version', 'Java_org_alilauncher_port263_Game263_phase', 'Java_org_alilauncher_port263_Game263_prepareGraphics',
                 *spv_names):
        assert len(re.findall(r'\b[Tt] ' + name + r'$', nm, re.M)) == 1, name

    # 7. Image gate unchanged (same image size compiled in).
    image = next(r['file'] for r in base['preflight'] if r['target'] == '/app0/jre25/lib/modules')
    dis = checked([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn',
                   '--disassemble-symbols=_ZN12_GLOBAL__N_114validate_imageEPKcmPm', elf], out, 'check-linked-image-gate')
    assert hex(image['bytes']) in Path(dis['log']['path']).read_text().lower()

    preflight = [r for r in base['preflight'] if r['target'].startswith('/app0/') and r['target'] != '/app0/game263/boot.jar']
    preflight.insert(1, dict(target='/app0/game25/boot.jar', file=boot_row))
    report('game25-263.json', dict(executable=bind(elf), outputDirectory=str(out), recipe=bind(__file__), buildId=identity,
           base=base['executable'], bootJar=boot_row, preflight=preflight, orbisJars=ORBIS_JARS,
           sources={n: bind(HERE / n) for n in ('receipt25.hpp', 'transaction25.cpp', 'game25/Game263.java', 'game25/JnaBootstrapFix.java', 'game25/NetworkStartup247.java')},
           shadercScope=bind(out / 'shaderc-scope.c'), spirvToolsNames=spv_names, versions=VERSIONS,
           commands=steps, physicalTested=False))


if __name__ == '__main__':
    main()
