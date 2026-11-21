"""AliLauncher native integration by AliHashemYT. Build only the two opt-in game executables."""
from pathlib import Path
import ctypes
import json
import os
import runpy
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run

previous = runpy.run_path(str(HERE.parent / 'mega254/build_games.py'))
receipt, swap, edit = (previous[k] for k in ('receipt', 'swap', 'edit_once'))
replace_body = runpy.run_path(str(HERE.parent / 'openjdk/prepare-source.py'))['replace_function']


def c2():
    old = receipt('game-c2-254.json')
    manifest = receipt('alilauncher-c2-runtime252.json')['patchedCore']
    assert bind(manifest['path']) == manifest
    core = json.loads(Path(manifest['path']).read_text())
    out = output('alilauncher-c2-game255')
    link = list(old['link']['command'])
    steps = []
    objects = []
    for unit_name in ('share-classfile-classLoader.o', 'share-runtime-arguments.o'):
        unit = next(u for u in core['units'] if u['member'] == unit_name)
        assert bind(unit['source']['path']) == unit['source']
        source = Path(unit['source']['path'])
        text = source.read_text(encoding='utf8')
        if unit_name.startswith('share-classfile'):
            # jzfile and jzentry here are HotSpot's private view of libzip's opaque handles.
            declarations = """
extern "C" int JDK_Canonicalize(const char*, char*, int);
extern "C" jzfile* ZIP_Open(const char*, char**);
extern "C" void ZIP_Close(jzfile*);
extern "C" jzentry* ZIP_FindEntry(jzfile*, const char*, jint*, jint*);
extern "C" jboolean ZIP_ReadEntry(jzfile*, jzentry*, unsigned char*, char*);
extern "C" jzentry* ZIP_GetNextEntry(jzfile*, jint);
extern "C" jint ZIP_CRC32(jint, const jbyte*, jint);
"""
            text = edit(text, 'void ClassLoader::load_java_library() {', declarations + '\nvoid ClassLoader::load_java_library() {')
            text = replace_body(text, 'void ClassLoader::load_java_library()', '  CanonicalizeEntry = &JDK_Canonicalize;')
            text = replace_body(text, 'void ClassLoader::load_zip_library()', """
  ZipOpen = &ZIP_Open;
  ZipClose = &ZIP_Close;
  FindEntry = &ZIP_FindEntry;
  ReadEntry = &ZIP_ReadEntry;
  GetNextEntry = &ZIP_GetNextEntry;
  Crc32 = &ZIP_CRC32;""")
            text = replace_body(text, 'void ClassLoader::load_jimage_library()', """
  JImageOpen = &JIMAGE_Open;
  JImageClose = &JIMAGE_Close;
  JImageFindResource = &JIMAGE_FindResource;
  JImageGetResource = &JIMAGE_GetResource;
  ali_c2_vm_phase("C2 255 static image reader bound");""")
            anchor = 'JImage_file =(*JImageOpen)(modules_path, &error);'
            text = edit(text, anchor, anchor + '\n  ali_c2_vm_phase(JImage_file ? "C2 module image opened" : "C2 module image open failed");')
        else:
            checkpoints = [
                ('jint Arguments::parse(const JavaVMInitArgs* initial_cmd_args) {', 'C2 255 options entered'),
                ('JVMFlag::check_all_flag_declarations();', 'C2 flag declarations checked'),
                ('char *vmoptions = ClassLoader::lookup_vm_options();', 'C2 image options returned'),
                ('jint result = parse_vm_init_args(cur_vm_options_args,', None)]
            for anchor, description in checkpoints:
                replacement = (anchor + '\n  ali_c2_vm_phase("' + description + '");') if description else ('ali_c2_vm_phase("C2 process configured options");\n  ' + anchor)
                text = edit(text, anchor, replacement)
        src = out / source.name
        src.write_text('extern "C" void ali_c2_vm_phase(const char*);\n' + text, encoding='utf8')
        obj = out / unit_name
        cmd = list(unit['command'])
        cmd[cmd.index('-c')+1] = str(src)
        cmd[cmd.index('-o')+1] = str(obj)
        steps.append(run(cmd, out, 'compile-' + obj.stem))
        objects.append(obj)
    original = next(p for p in link if p.endswith('embedded-c2.a'))
    archive = out / 'embedded-c2.a'
    shutil.copyfile(original, archive)
    steps.append(run([LLVM/'llvm-ar.exe', 'r', archive, *objects], out, 'update-archive'))
    swap(link, original, archive)
    elf = out / 'game-c2.elf'
    swap(link, old['executable']['path'], elf)
    steps.append(run(link, out, 'link-c2'))
    assert b'C2 255 static image reader bound' in elf.read_bytes()
    report('game-c2-255.json', dict(executable=bind(elf), link=steps[-1], commands=steps,
                                  physicalTested=False, vmPolicyChanged=False))


def mesa_arguments(command):
    # Meson stores a Windows command line. Preserve quote and backslash semantics.
    split = ctypes.windll.shell32.CommandLineToArgvW
    split.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    split.restype = ctypes.POINTER(ctypes.c_wchar_p)
    count = ctypes.c_int()
    argv = split(command, ctypes.byref(count))
    if not argv:
        raise OSError('Invalid Mesa compile command')
    try:
        return argv[:count.value]
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(argv, ctypes.c_void_p))


def graphics():
    old = receipt('minecraft263-game254.json')
    base = Path(old['outputDirectory'])
    out = output('minecraft263-game255')
    link = list(old['commands'][-1]['command'])
    mesa = next(Path(s) for s in link if s.endswith('libEGL.a')).parents[2]
    db = json.loads((mesa/'compile_commands.json').read_text())
    row = next(r for r in db if r['file'].endswith('/ralloc.c'))
    original = (mesa/row['file']).resolve()
    assert bind(original)['sha256'] == '6dc89e02827717d64e1596d91894935a589a3366c378de7c928795a2cd22731a'
    text = original.read_text(encoding='utf8')
    anchor = 'ptr = ralloc_array(ctx, char, n + 1);\n   memcpy(ptr, str, n);'
    assert text.count(anchor) == 2
    text = text.replace(anchor, 'if (n == SIZE_MAX)\n      return NULL;\n   ptr = ralloc_size(ctx, n + 1);\n   if (unlikely(ptr == NULL))\n      return NULL;\n   memcpy(ptr, str, n);')
    src = out/'ralloc.c'
    src.write_text(text, encoding='utf8')
    # Run the actual patched copy routines at -O3 on the host under forced allocation failure.
    helpers = '\n'.join(text[text.index('char *\n'+name+'('):text.index('\n}', text.index('char *\n'+name+'('))+2] for name in ['ralloc_strdup','ralloc_strndup'])
    test = out/'alloc_test.c'
    test.write_text((HERE/'alloc_test.in').read_text().replace('/* ROUTINES */',helpers))
    host = out/'alloc_test.exe'
    steps = [run([LLVM/'clang.exe','-O3',test,'-o',host],out,'compile-oom-regression'),run([host],out,'exercise-oom-regression')]
    obj = out/'ralloc.o'
    cmd = mesa_arguments(row['command'])
    cmd[cmd.index('-o')+1] = str(obj)
    cmd[cmd.index('-c')+1] = str(src)
    cmd[1:1] = ['-I',str(original.parent)]
    for flag in ['-MF','-MQ','-MT']:
        if flag in cmd: del cmd[cmd.index(flag):cmd.index(flag)+2]
    if '-MD' in cmd: cmd.remove('-MD')
    steps.append(run(cmd,out,'compile-mesa-allocator',cwd=mesa))
    link.insert(link.index(str(base/'game-main.o')),str(obj))
    gamejar = next(r['file']['path'] for r in old['preflight'] if r['target'].endswith('client.jar'))
    with zipfile.ZipFile(gamejar) as jar:
        assert b'max.bg.threads' in jar.read('net/minecraft/util/Util.class')
    identity = old['buildId'].replace('v254','v255')
    for name in ('early.h','java25_identity.h','sdl_probe_identity.h'):
        (out/name).write_text((base/name).read_text(encoding='utf8').replace(old['buildId'],identity), encoding='utf8')
    for step in old['commands'][:-1]:
        cmd = list(step['command'])
        source = Path(cmd[cmd.index('-c')+1])
        original_obj = Path(cmd[cmd.index('-o')+1])
        source_text = source.read_text(encoding='utf8')
        if source.name == 'game_main.cpp':
            source_text = edit(source_text, '"-XX:ActiveProcessorCount=4"', '"-Dmax.bg.threads=1","-XX:ActiveProcessorCount=4"')
        (out/source.name).write_text(source_text,encoding='utf8')
        cmd[1:1] = ['-I',str(out)]
        swap(cmd, source, out/source.name)
        swap(cmd, original_obj, out/original_obj.name)
        steps.append(run(cmd,out,'compile-'+original_obj.stem))
        swap(link, original_obj, out/original_obj.name)
    elf = out/'game263.elf'
    swap(link, old['executable']['path'], elf)
    steps.append(run(link,out,'link-game263'))
    data = elf.read_bytes()
    assert identity.encode() in data and b'-Dmax.bg.threads=1' in data and old['buildId'].encode() not in data
    report('minecraft263-game255.json',dict(executable=bind(elf),preflight=old['preflight'],buildId=identity,
        outputDirectory=str(out),recipe=bind(__file__),commands=steps,mesaSource=bind(original),patchedMesa=bind(src),physicalTested=False))


if __name__=='__main__':
    {'c2':c2,'26.3':graphics}[sys.argv[1]]()
