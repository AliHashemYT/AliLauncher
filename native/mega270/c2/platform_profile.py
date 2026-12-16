"""AliLauncher by AliHashemYT. 2.70: the Orbis GLFW gives Minecraft 1.13 to 1.16 the OpenGL context they were written for.

Those versions ask for "any" profile with a version below 3.2 (or none at all) and then use fixed-function OpenGL. Until
now only a request that names the compatibility profile got one (1.8.9). 1.17 and newer name the core profile and get
exactly what they got before. The edited source, the object and the archive are new files; the 2.69 archive stays."""
import json
import os
import shutil
import subprocess
from pathlib import Path

from common import LLVM, ROOT, bind, run

RECEIPT = json.loads((ROOT / 'native/legacy-lwjgl2/platform-build.json').read_text(encoding='utf8'))
OLD = ('    target.profile=cc->profile==GLFW_OPENGL_COMPAT_PROFILE?GLFW_OPENGL_COMPAT_PROFILE:GLFW_OPENGL_CORE_PROFILE;owner=window;')
BUMP = '    if(target.major<3 || (target.major==3&&target.minor<2)){target.major=3;target.minor=2;}\n'
NEW = ('    /* Or no profile was named and the version is older than profiles are (Minecraft 1.13 to 1.16). */\n'
       '    target.profile=cc->profile==GLFW_OPENGL_COMPAT_PROFILE||(cc->profile==GLFW_OPENGL_ANY_PROFILE&&(cc->major<3||(cc->major==3&&cc->minor<2)))'
       '?GLFW_OPENGL_COMPAT_PROFILE:GLFW_OPENGL_CORE_PROFILE;owner=window;')


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:120])
    return text.replace(old, new)


def member(archive, name):
    return subprocess.run([str(LLVM / 'llvm-ar.exe'), 'p', str(archive), name], capture_output=True, check=True).stdout


def build(out, steps):
    base, archive = Path(RECEIPT['source']['path']), Path(RECEIPT['archive']['path'])
    assert bind(base) == RECEIPT['source'] and bind(archive) == RECEIPT['archive']
    text = base.read_text(encoding='utf8')
    assert BUMP in text  # target changes there, so the edit reads cc, the request itself
    source = out / 'platform_generic.c'
    source.write_text(once(text, OLD, NEW), encoding='utf8')
    name = RECEIPT['changedArchiveMembers'][0]
    old_out = archive.parent

    def again(label, changes):
        """A recorded command of the 2.69 archive with other files."""
        c = list(next(x['command'] for x in RECEIPT['commands'] if Path(x['log']['path']).stem == label))
        for a, b in changes.items():
            assert c.count(str(a)) == 1, (label, a)
            c[c.index(str(a))] = str(b)
        return c

    def compile_platform(label, src, dest, old_dest):
        c = again(label, {base: src, old_out / old_dest: dest})
        c[1:1] = ['-I', str(base.parent)]
        steps.append(run(c, out, label))

    # The recorded commands must still make the shipped object from the unchanged source.
    control = out / 'control'
    control.mkdir()
    compile_platform('compile-target', base, control / name, name)
    assert code(control / name) == code_bytes(out, member(archive, name)), 'the toolchain makes another platform object now'
    compile_platform('compile-target', source, out / name, name)
    target = out / 'libglfw_orbis_generic17.a'
    shutil.copyfile(archive, target)
    target.chmod(0o666)
    steps.append(run([LLVM / 'llvm-ar.exe', 'r', target, out / name], out, 'replace-platform-member'))
    names = subprocess.run([str(LLVM / 'llvm-ar.exe'), 't', str(archive)], capture_output=True, text=True, check=True).stdout.split()
    assert names == subprocess.run([str(LLVM / 'llvm-ar.exe'), 't', str(target)], capture_output=True, text=True, check=True).stdout.split()
    assert [n for n in names if member(archive, n) != member(target, n)] == [name]
    return archive, target, host_test(out, steps, source, compile_platform, again, old_out)


def host_test(out, steps, source, compile_platform, again, old_out):
    """The real GLFW with the new platform file on the PC; EGL is supplied by the test, which checks every request."""
    reference = (old_out / 'display_reference.c').read_text(encoding='utf8')
    hints = ('glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);'
             'glfwWindowHint(GLFW_OPENGL_PROFILE,compat?GLFW_OPENGL_COMPAT_PROFILE:GLFW_OPENGL_CORE_PROFILE);')
    assert reference.count(hints) == 3
    reference = reference.replace(hints, 'asked();')
    reference = once(reference, 'int main(int argc,char** argv){', '''static int asks;
static void asked(void){switch(asks){
 case 0:glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);glfwWindowHint(GLFW_OPENGL_PROFILE,compat?GLFW_OPENGL_COMPAT_PROFILE:GLFW_OPENGL_CORE_PROFILE);break;
 case 1:break; /* Minecraft 1.13, 1.14: nothing */
 case 2:glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,2);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,0);break; /* 1.15, 1.16 */
 case 3:glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_CORE_PROFILE);glfwWindowHint(GLFW_OPENGL_FORWARD_COMPAT,GLFW_TRUE);break; /* 1.17 to 1.20.4 */
 case 4:glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);break; /* no profile named, 3.2: core as before */
}}
int main(int argc,char** argv){
    /* The linked input test owns the real main and passes no arguments on, so the request comes in the environment. */
    static char*given[2];const char*ask=getenv("ALI_ASK");if(ask&&*ask){given[0]=(char*)"reference";given[1]=(char*)ask;argc=2;argv=given;}
''')
    reference = once(reference, 'compat=argc==2&&!strcmp(argv[1],"--compat");',
                     'asks=argc==2&&!strcmp(argv[1],"--mc113")?1:argc==2&&!strcmp(argv[1],"--mc115")?2:argc==2&&!strcmp(argv[1],"--mc117")?3:argc==2&&!strcmp(argv[1],"--any32")?4:0;compat=asks==1||asks==2||(argc==2&&!strcmp(argv[1],"--compat"));')
    # The input test that runs next in the same program asks for a core window itself.
    reference = once(reference, '"real upstream errors and lifecycle exercised");', '"real upstream errors and lifecycle exercised");compat=0;')
    ref, exe = out / 'display_reference.c', out / 'display-reference.exe'
    ref.write_text(reference, encoding='utf8')
    compile_platform('compile-host', source, out / 'host-platform.o', 'host-platform.o')
    steps.append(run(again('compile-real-GLFW-reference', {old_out / 'display_reference.c': ref, old_out / 'display_reference.o': out / 'display_reference.o'}), out, 'compile-real-GLFW-reference'))
    link = {old_out / 'host-platform.o': out / 'host-platform.o', old_out / 'display_reference.o': out / 'display_reference.o', old_out / 'display-reference.exe': exe}
    steps.append(run(again('link-real-GLFW-reference', link), out, 'link-real-GLFW-reference'))
    # The same test must fail with the 2.69 platform file, or it would prove nothing.
    old_exe = out / 'display-reference-269.exe'
    steps.append(run(again('link-real-GLFW-reference', {**link, old_out / 'host-platform.o': old_out / 'host-platform.o', old_out / 'display-reference.exe': old_exe}), out, 'link-reference-269'))
    env = dict(os.environ, PATH=str(LLVM) + os.pathsep + os.environ.get('PATH', ''))

    def play(program, args):
        (out / 'display.pending').unlink(missing_ok=True)
        return subprocess.run([str(program), *args], capture_output=True, text=True, cwd=out, env=dict(env, ALI_ASK=args[0] if args and args[0] in ('--mc113', '--mc115', '--mc117', '--any32') else ''), timeout=60)
    results = {}
    for mode in ([], ['--compat'], ['--cleanup-failure'], ['--mc113'], ['--mc115'], ['--mc117'], ['--any32']):
        new, old = play(exe, mode), play(old_exe, mode)
        key = ' '.join(mode) or 'core'
        assert new.returncode == 0, (key, new.stderr)
        assert (old.returncode != 0) == (key in ('--mc113', '--mc115')), (key, old.stderr)
        results[key] = {'new': 'passed', 'with269': 'passed' if not old.returncode else old.stderr.strip()}
    print('GLFW requests:', results, flush=True)
    return results


def code(path):
    """Instructions, relocations and constants; not the file names inside the object."""
    a = subprocess.run([str(LLVM / 'llvm-objdump.exe'), '-dr', '--no-show-raw-insn', str(path)], capture_output=True, text=True, check=True).stdout
    b = subprocess.run([str(LLVM / 'llvm-readelf.exe'), '-x', '.rodata', '-x', '.data', '-p', '.rodata.str1.1', str(path)], capture_output=True, text=True).stdout
    strip = lambda t: '\n'.join(l for l in t.splitlines() if 'file format' not in l and not l.startswith('File:'))  # noqa: E731
    return strip(a) + strip(b)


def code_bytes(out, data):
    p = out / 'shipped-member.o'
    p.write_bytes(data)
    return code(p)
