"""Apply small, audited platform changes to the hash-verified Mesa 25.0.7 tree.

Every edit starts from the verified archive, never from an already patched file.
No OpenGL result or graphics capability is synthesized by these changes.
"""
import hashlib
import json
from pathlib import Path
import tarfile


def apply(source: Path, archive: Path, receipt: Path):
    edits = {
        'src/util/futex.h': [
            ('#if THREAD_SANITIZER\n', '#if THREAD_SANITIZER || defined(__ORBIS__)\n'),
        ],
        'src/util/detect_os.h': [
            ('#if defined(__FreeBSD__) || defined(__FreeBSD_kernel__)\n',
             '#if (defined(__FreeBSD__) || defined(__FreeBSD_kernel__)) && !defined(__ORBIS__)\n'),
            ('#if defined(__linux__)\n',
             '#if defined(__ORBIS__)\n#define DETECT_OS_ORBIS 1\n#define DETECT_OS_POSIX 1\n#endif\n\n#if defined(__linux__)\n'),
            ('#ifndef DETECT_OS_ANDROID\n',
             '#ifndef DETECT_OS_ORBIS\n#define DETECT_OS_ORBIS 0\n#endif\n#ifndef DETECT_OS_ANDROID\n'),
        ],
        'src/util/os_misc.c': [
            ('#elif DETECT_OS_OPENBSD || DETECT_OS_FREEBSD\n#  include <sys/resource.h>',
             '#elif DETECT_OS_ORBIS\n#  include <unistd.h>\n#elif DETECT_OS_OPENBSD || DETECT_OS_FREEBSD\n#  include <sys/resource.h>'),
            ('#elif DETECT_OS_APPLE || DETECT_OS_BSD\n   size_t len = sizeof(*size);',
             '#elif DETECT_OS_ORBIS\n   /* No trustworthy available-memory query is exposed by this adapter. */\n   (void)size;\n   return false;\n#elif DETECT_OS_APPLE || DETECT_OS_BSD\n   size_t len = sizeof(*size);'),
        ],
        'src/util/u_thread.c': [
            ('#ifdef __FreeBSD__\n', '#if defined(__FreeBSD__) && !defined(__ORBIS__)\n'),
            ('#if defined(HAVE_PTHREAD) && !defined(__APPLE__) && !defined(__HAIKU__) && !defined(__managarm__)\n',
             '#if defined(HAVE_PTHREAD) && !defined(__APPLE__) && !defined(__HAIKU__) && !defined(__managarm__) && !defined(__ORBIS__)\n'),
        ],
        'src/util/u_thread.h': [
            ('#if DETECT_OS_APPLE\n', '#if DETECT_OS_APPLE || DETECT_OS_ORBIS\n'),
        ],
        # --wincompat is correct for a Windows target, but these scanners target
        # Orbis. Use the generator's ordinary POSIX skeleton on a Windows host.
        'meson.build': [
            ("prog_flex = [prog_flex, '--wincompat']", "prog_flex = [prog_flex]"),
            ("prog_flex_cpp += '-D__STDC_VERSION__=199901'", "# Orbis C++ scanners use the target's native inttypes.h declarations."),
        ],
        'src/gallium/targets/osmesa/meson.build': [
            ('libosmesa = shared_library(\n', 'libosmesa = static_library(\n'),
            ('  vs_module_defs : osmesa_def,\n', ''),
            ("  soversion : host_machine.system() == 'windows' ? '' : '8',\n", ''),
            ("  version : '8.0.0',\n", ''),
            ("  darwin_versions : '9.0.0',\n", ''),
        ],
        'src/mapi/glapi/meson.build': [
            ('static_glapi_args = []\n',
             "static_glapi_args = []\n# Orbis uses upstream portable C dispatch, not desktop FS-indexed assembly.\n"
             "orbis_c_glapi = cc.get_define('__ORBIS__') == '1'\n"
             "if orbis_c_glapi\n  static_glapi_args += ['-UUSE_X86_ASM', '-UUSE_X86_64_ASM', '-UUSE_SPARC_ASM']\nendif\n"),
            ("if with_asm_arch == 'x86'\n", "if with_asm_arch == 'x86' and not orbis_c_glapi\n"),
            ("elif with_asm_arch == 'x86_64'\n", "elif with_asm_arch == 'x86_64' and not orbis_c_glapi\n"),
            ("elif with_asm_arch == 'sparc'\n", "elif with_asm_arch == 'sparc' and not orbis_c_glapi\n"),
        ],
        'src/compiler/glsl/builtin_functions.cpp': [
            ('#include "util/hash_table.h"\n', '#include "util/hash_table.h"\n'
             '#ifdef __ORBIS__\n// The SDK math helpers collide with GLSL builder method names.\n'
             '#undef _isinf\n#undef _isnan\n#endif\n'),
        ],
        'src/gallium/auxiliary/hud/hud_context.c': [
            ('#if DETECT_OS_POSIX\n', '#if DETECT_OS_POSIX && !DETECT_OS_ORBIS\n'),
        ],
        'src/c11/impl/time.c': [
            ('int c23_timespec_get(struct timespec *ts, int base)\n{',
             'int c23_timespec_get(struct timespec *ts, int base)\n{\n'
             '#ifdef __ORBIS__\n    return mesa_orbis_timespec_get(ts, base);\n#endif'),
            ('#include "c11/time.h"\n', '#include "c11/time.h"\n#ifdef __ORBIS__\n#include "runtime_adapter.h"\n#endif\n'),
        ],
        'src/util/cnd_monotonic.c': [
            ('#include <assert.h>\n', '#include <assert.h>\n#ifdef __ORBIS__\n#include "runtime_adapter.h"\n#endif\n'),
            ('#ifndef __APPLE__\n', '#if !defined(__APPLE__) && !defined(__ORBIS__)\n'),
            ('#ifdef __APPLE__\n   // Convert', '#ifdef __ORBIS__\n   int rt = mesa_orbis_cond_timedwait(&cond->cond, mtx, abs_time);\n#elif defined(__APPLE__)\n   // Convert'),
            ('#ifdef _WIN32\n   InitializeConditionVariable((PCONDITION_VARIABLE)cond);',
             '#ifdef __ORBIS__\n   /* Native default uses realtime; no undersized SDK attr storage. */\n'
             '   return pthread_cond_init(&cond->cond, NULL) == 0 ? thrd_success : thrd_error;\n'
             '#elif defined(_WIN32)\n   InitializeConditionVariable((PCONDITION_VARIABLE)cond);'),
        ],
        'src/c11/impl/threads_posix.c': [
            ('#include "c11/threads.h"\n', '#include "c11/threads.h"\n#ifdef __ORBIS__\n#include "runtime_adapter.h"\n#endif\n'),
            ('    if ((type & mtx_recursive) == 0) {\n',
             '#ifdef __ORBIS__\n    return mesa_orbis_mutex_init(mtx, (type & mtx_recursive) != 0) == 0 ? thrd_success : thrd_error;\n#endif\n'
             '    if ((type & mtx_recursive) == 0) {\n'),
        ],
        # Trace actual allocations at the failing context initialization
        # boundary. These diagnostics never replace a null pointer or skip GL.
        'src/mesa/main/shared.c': [
            ('#include "util/u_process.h"\n', '#include "util/u_process.h"\n#ifdef __ORBIS__\n#include "runtime_adapter.h"\n#endif\n'),
            ('   shared = CALLOC_STRUCT(gl_shared_state);\n',
             '   shared = CALLOC_STRUCT(gl_shared_state);\n#ifdef __ORBIS__\n'
             '   mesa_orbis_trace_allocation("mesa-shared-allocated", ctx, shared, sizeof(*shared));\n#endif\n'),
            ('   shared->DefaultFragmentShader = _mesa_new_ati_fragment_shader(ctx, 0);\n',
             '   shared->DefaultFragmentShader = _mesa_new_ati_fragment_shader(ctx, 0);\n#ifdef __ORBIS__\n'
             '   mesa_orbis_trace_allocation("mesa-shared-ati-assigned", shared, shared->DefaultFragmentShader, sizeof(*shared->DefaultFragmentShader));\n#endif\n'),
            ('   return shared;\n', '   #ifdef __ORBIS__\n'
             '   mesa_orbis_trace_allocation("mesa-shared-initialized", shared, shared->DefaultFragmentShader, sizeof(*shared));\n#endif\n'
             '   return shared;\n'),
        ],
        'src/mesa/main/atifragshader.c': [
            ('#include "state_tracker/st_program.h"\n', '#include "state_tracker/st_program.h"\n#ifdef __ORBIS__\n#include "runtime_adapter.h"\n#endif\n'),
            ('   struct ati_fragment_shader *s = CALLOC_STRUCT(ati_fragment_shader);\n',
             '   struct ati_fragment_shader *s = CALLOC_STRUCT(ati_fragment_shader);\n#ifdef __ORBIS__\n'
             '   mesa_orbis_trace_allocation("mesa-ati-allocated", ctx, s, sizeof(*s));\n#endif\n'),
        ],
        'src/mesa/program/program.c': [
            ('#include "state_tracker/st_context.h"\n', '#include "state_tracker/st_context.h"\n#ifdef __ORBIS__\n#include "runtime_adapter.h"\n#endif\n'),
            ('   ctx->ATIFragmentShader.Current = ctx->Shared->DefaultFragmentShader;\n',
             '   ctx->ATIFragmentShader.Current = ctx->Shared->DefaultFragmentShader;\n#ifdef __ORBIS__\n'
             '   mesa_orbis_trace_allocation("mesa-program-ati-reference", ctx->Shared, ctx->ATIFragmentShader.Current, sizeof(*ctx->ATIFragmentShader.Current));\n#endif\n'),
        ],
    }
    receipts = []
    with tarfile.open(archive) as tar:
        for name, replacements in edits.items():
            original = tar.extractfile('mesa-25.0.7/' + name).read()
            text = original.decode('utf-8')
            for old, new in replacements:
                if old not in text:
                    raise RuntimeError(f'Mesa patch anchor missing: {name}: {old!r}')
                text = text.replace(old, new)
            patched = text.encode('utf-8')
            path = source / name
            if not path.exists() or path.read_bytes() != patched:
                path.write_bytes(patched)
            receipts.append({'file': name, 'originalSha256': hashlib.sha256(original).hexdigest(),
                             'patchedSha256': hashlib.sha256(patched).hexdigest()})
    receipt.write_text(json.dumps({'schema': 1, 'patches': receipts}, indent=2), encoding='utf-8')
    return receipts
