"""AliLauncher by AliHashemYT. 2.62 frontend: every Java 17 game runs on C2 + Parallel GC.

2.61 PS4 result: "Vanilla 1.20.1 - C2 Parallel GC" plays well. Until now only that one profile
(i-c2-1201) was handed to /app0/game-c2.bin; every other non-26.3 instance re-executed the launcher
(eboot.bin, C1 + Serial GC). game-c2.bin is the same launcher/game link with only the Java core
replaced (native/mega253/build_game17.py), so it runs the same game paths (1.8.9, Fabric, Forge, ...).

Stays on C1:
- the "Vanilla 1.20.1 - C1 comparison" profile (i-c1-1201), kept as a working fallback;
- an instance whose folder holds runtime-c1.ini, or every instance when the launcher root holds
  runtime-c1.ini (both plain files; the user can create them over FTP).

Only core/platform.cpp changes. It is recompiled with the 2.53 command and the 2.53 link is repeated
with that one object replaced; every other object is asserted unchanged.
"""
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run

OLD = '''extern "C" int ali_c2_game_profile() {
    return !strcmp(selected.id,"i-c2-1201") && !strcmp(selected.minecraft,"1.20.1") &&
           !strcmp(selected.loader,"vanilla") && regular((std::string(ROOT)+"/instances/i-c2-1201/runtime-comparison253.ini").c_str());
}'''
NEW = '''extern "C" int ali_c2_game_profile() {
    /* 2.62: every Java 17 game runs on C2 + Parallel GC. The C1 comparison profile stays on C1, and so does
     * any instance holding runtime-c1.ini, or all of them while the launcher root holds runtime-c1.ini. */
    if (!strcmp(selected.id,"i-c1-1201")) return 0;
    const std::string root = std::string(ROOT);
    if (regular((root+"/runtime-c1.ini").c_str())) return 0;
    if (!selected.id[0] || strchr(selected.id,'/') || strstr(selected.id,"..")) return 0;
    if (regular((root+"/instances/"+selected.id+"/runtime-c1.ini").c_str())) return 0;
    return regular("/app0/game-c2.bin");
}'''


def checked(cmd, out, label):
    row = run(cmd, out, label)
    assert not row['exitCode'], row['log']['path']
    return row


def main():
    base = json.loads((ROOT / 'artifacts/frontend253.json').read_text())
    assert bind(base['executable']['path']) == base['executable']
    base_out = Path(base['outputDirectory'])
    by_label = {Path(c['log']['path']).stem: c['command'] for c in base['commands']}
    out = output('alilauncher-frontend262')
    print(out, flush=True)
    steps = []

    src = base_out / 'frontend-source/core/platform.cpp'
    text = src.read_text(encoding='utf8')
    assert text.count(OLD) == 1
    new_src = out / 'platform.cpp'
    new_src.write_text(text.replace(OLD, NEW), encoding='utf8')

    compile_cmd = list(by_label['native-frontend-platform'])
    i = compile_cmd.index('-c')
    assert Path(compile_cmd[i + 1]) == src, compile_cmd[i + 1]
    old_obj = compile_cmd[compile_cmd.index('-o') + 1]
    compile_cmd[i + 1] = str(new_src)
    new_obj = out / 'frontend-platform.o'
    compile_cmd[compile_cmd.index('-o') + 1] = str(new_obj)
    # The source moved out of core/; keep its own directory's headers reachable.
    compile_cmd[1:1] = ['-I', str(src.parent)]
    steps.append(checked(compile_cmd, out, 'compile-platform-262'))

    link = list(by_label['link-C1'])
    assert link.count(old_obj) == 1, old_obj
    link[link.index(old_obj)] = str(new_obj)
    old_elf = link[link.index('-o') + 1]
    assert Path(old_elf) == Path(base['executable']['path'])
    elf = out / 'launcher262.elf'
    link[link.index('-o') + 1] = str(elf)
    steps.append(checked(link, out, 'link-C1-262'))

    # Every link input except the platform object is the 2.53 file, unchanged.
    inputs = [a for a in link if a.endswith(('.o', '.a')) and Path(a).exists()]
    for a in inputs:
        if a != str(new_obj):
            assert a in by_label['link-C1']
    strings = elf.read_bytes()
    assert b'/app0/game-c2.bin' in strings and b'runtime-c1.ini' in strings
    report('frontend262.json', dict(schema=1, status='frontend_c2_for_all_java17_games_linked',
        outputDirectory=str(out), base=bind(ROOT / 'artifacts/frontend253.json'),
        executable=bind(elf), platformSource=bind(new_src), platformObject=bind(new_obj),
        builder=bind(__file__), commands=steps, c1Profiles=['i-c1-1201', '<instance>/runtime-c1.ini',
        '<root>/runtime-c1.ini'], physicalPS4Tested=False))


if __name__ == '__main__':
    main()
