"""Reuse the validated Orbis resolver body, recompiled against Java25 contracts."""
from common import *
import importlib.util
def prepare(out):
    origin=ROOT/'native/openjdk/build-zero-runtime.py'
    spec=importlib.util.spec_from_file_location('existing_orbis_resolver',origin)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    source=out/'ali25_native_realpath.cpp';source.write_text(module.NATIVE_REALPATH,encoding='utf8')
    return dict(source=bind(source),generator=bind(origin),nativeErrnoAvailable=False,
        kernelInterfaces=['sceKernelGetModuleList','sceKernelGetModuleInfo','sceKernelDlsym','sceKernelQueryMemoryProtection'],
        nativeExport='realpath',requiredModule='libSceLibcInternal',java17VmObjectsReused=0)
