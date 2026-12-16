"""AliLauncher - created and maintained by AliHashemYT. 2.71: the parts of the Java 25 VM that game25.bin and game263.bin
share and that must fit the packaged image: the VM's own gate (image size, metadata pairs) and Files.copy."""
from pathlib import Path
import json, re, shutil, sys
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'native/launcher-v251'))
from common import LLVM, bind, run
sys.path.insert(0, str(HERE.parent / 'splash'))
from splash_build import once, at
MODULES = '/app0/jre25/lib/modules'
MIB = 1 << 20
image = lambda: json.loads((ROOT / 'artifacts/desktop271.json').read_text(encoding='utf8'))


def pins(text, preflight):
    """The row of the image in a header, and in the list of checked files."""
    new = image()['image']; assert bind(new['path']) == new
    old = next(r['file'] for r in preflight if r['target'] == MODULES)
    row = lambda f: f'{{"{MODULES}",{f["bytes"]}ULL,"{f["sha256"]}"}}'
    return once(text, row(old), row(new)), [dict(r, file=new) if r['target'] == MODULES else r for r in preflight]


def replace(out, link, name, obj, steps, label):
    """One object of a static archive, in a private copy of the archive."""
    old = next(a for a in link if a.endswith(name)); archive = obj.parent / name; shutil.copyfile(old, archive)
    members = lambda a, when: Path(run([LLVM / 'llvm-ar.exe', 't', a], out, f'{label}-members-{when}')['log']['path']).read_text().split()
    before = members(old, 'before'); assert before.count(obj.name) == 1, obj.name
    steps.append(run([LLVM / 'llvm-ar.exe', 'r', archive, obj], out, f'{label}-replace'))
    assert members(archive, 'after') == before
    at(link, old.replace('\\', '/'), archive)


def build(out, link, main_text, steps):
    """The VM refuses to start with options that its own gate (os::init_2) does not know. That stopped every 26.4 start of
    2.68 to 2.70 before Minecraft, and no PC run can see it. So the gate gets the pair game25.bin asks for, and every
    condition of the gate is checked here against the options that main_text really passes."""
    folder = out / 'vm'; folder.mkdir()
    base = json.loads((ROOT / 'artifacts/minecraft263-game258.json').read_text(encoding='utf8'))
    command = next(c['command'] for c in base['commands'] if 'compile-image-gate-primitives' in c['log']['path'])
    source = Path(command[command.index('-c') + 1]); text = source.read_text(encoding='utf8')
    shutil.copyfile(HERE / 'vm_metadata_policy.h', folder / 'vm_metadata_policy.h')  # next to the source, so it is found first
    text = once(text, 'metadata pair16/128MiB or64/192MiB', 'metadata pair16/128MiB or64/192MiB or64/288MiB')
    text = once(text, f"const uint64_t pinned_image_bytes = {base['pinnedImageBytes']}ULL;", f"const uint64_t pinned_image_bytes = {image()['image']['bytes']}ULL;")
    copy, obj = folder / source.name, folder / 'java25-hotspot-primitives.o'; copy.write_text(text, encoding='utf8')
    command[command.index('-c') + 1], command[command.index('-o') + 1] = str(copy), str(obj)
    steps.append(run(command, out, 'compile-vm-gate'))
    replace(out, link, 'libhotspot25-game.a', obj, steps, 'vm-gate')

    # Files.copy(Path, Path) hands over the file type with the permissions. The Java 17 programs accept that since 1.98.
    copied = json.loads((ROOT / 'artifacts/launcher-fs-copy-1.98-v1.json').read_text(encoding='utf8'))
    def commands(o):
        if isinstance(o, list) and o and all(isinstance(x, str) for x in o): yield o
        elif isinstance(o, (list, dict)):
            for x in (o if isinstance(o, list) else o.values()): yield from commands(x)
    command = list(next(c for c in commands(copied) if '-c' in c and c[c.index('-c') + 1].endswith('orbis_fs.cpp')))
    source = ROOT / 'native/launcher-v205/orbis_fs.cpp'; assert 'mode &= 07777;' in source.read_text(encoding='utf8')
    obj = folder / 'orbis_fs.o'
    command[command.index('-c') + 1], command[command.index('-o') + 1], command[command.index('-MF') + 1] = str(source), str(obj), str(folder / 'orbis_fs.d')
    steps.append(run(command, out, 'compile-file-copy'))
    replace(out, link, 'libjava25-game239-bootstrap.a', obj, steps, 'file-copy')

    size = lambda name: int(re.search(r'"-' + name + r'=?(\d+)m"', main_text)[1]) * MIB
    options = set(re.findall(r'"(-X[^"%]*)"', main_text)); policy = (HERE / 'vm_metadata_policy.h').read_text(encoding='utf8')
    pairs = {(int(a) * MIB, int(b) * MIB) for a, b in re.findall(r'classes==(\d+)\*mib&&metaspace==(\d+)\*mib', policy)}
    gate = text[text.index('zero_state.limits_code = '):text.index('if (zero_state.limits_code)')]
    assert (size('XX:CompressedClassSpaceSize'), size('XX:MaxMetaspaceSize')) in pairs, 'the VM refuses this metadata pair'
    flags = {'UseSerialGC': '-XX:+UseSerialGC', 'ReduceSignalUsage': '-Xrs', '!UseNUMA ': '-XX:-UseNUMA', '!UseNUMAInterleaving': '-XX:-UseNUMAInterleaving',
             '!UseLargePages': '-XX:-UseLargePages', '!MaxFDLimit': '-XX:-MaxFDLimit', '!PerfAllowAtExitRegistration': '-XX:-PerfAllowAtExitRegistration'}
    for name, option in flags.items(): assert name in gate and option in options, (name, option)
    assert size('XX:MaxRAM') == 2048 * MIB
    print('VM gate: metadata MiB', sorted((a // MIB, b // MIB) for a, b in pairs), 'options accepted')


def linked(out, elf):
    """The same facts in the finished program."""
    def code(symbol, label): return Path(run([LLVM / 'llvm-objdump.exe', '-d', '--no-show-raw-insn', '--disassemble-symbols=' + symbol, elf], out, label)['log']['path']).read_text().lower()
    row = image(); size = code('_ZN12_GLOBAL__N_114validate_imageEPKcmPm', 'check-linked-image-gate')
    assert hex(row['image']['bytes']) in size and hex(row['base']['bytes']) not in size
    assert '0x12000000' in code('_ZN2os6init_2Ev', 'check-linked-vm-gate'), 'the linked VM does not know 288 MiB'
    copy = code('ps4jvm_fs_open', 'check-linked-file-copy'); assert '0xfff' in copy and ('0xffff' in copy or '$0x10' in copy), 'Files.copy fails in this program'
