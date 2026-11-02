"""Identify the actual pinned Java/platform/library gaps after the 1.31 JAR proof."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def binding(path,expected=None):
    path=Path(path).resolve();sha=hashlib.sha256(path.read_bytes()).hexdigest()
    if expected and expected!=sha:raise ValueError('Changed integration input '+str(path))
    return {'path':str(path),'sha256':sha}
def main():
    build_path=ROOT/'artifacts/lwjgl-native-build.json';build=json.loads(build_path.read_text())
    if build['sourceVersion']!='3.3.1' or build['sourceCommit']!='ad602750ad87939276d1889b28a757061e90715b':
        raise ValueError('Unexpected LWJGL revision')
    native=binding(build['archive'],build['archiveSha256'])
    source=ROOT/'.deps/lwjgl3-3.3.1/modules/lwjgl/core/src'
    paths={'platform':source/'main/java/org/lwjgl/system/Platform.java',
        'library':source/'main/java/org/lwjgl/system/Library.java',
        'memory':source/'generated/java/org/lwjgl/system/MemoryAccessJNI.java',
        'properties':ROOT/'native/libjava/orbis_properties.c',
        'moduleBackend':ROOT/'native/lwjgl/orbis_modules.c',
        'moduleJni':ROOT/'native/lwjgl/orbis_jni.c'}
    runtime_path=ROOT/'artifacts/openjdk-zero-nio-candidate.json';runtime=json.loads(runtime_path.read_text())
    registry=Path(runtime['registrySource']['path']);binding(registry,runtime['registrySource']['sha256']);paths['registry']=registry
    texts={key:path.read_text() for key,path in paths.items()}
    if 'mutable_literal("Orbis")' not in texts['properties'] or 'Unknown platform: ' not in texts['platform']:
        raise ValueError('Platform assumptions changed')
    if 'static { Library.initialize(); }' not in texts['memory'] or 'loadSystem("org.lwjgl", JNI_LIBRARY_NAME);' not in texts['library']:
        raise ValueError('Actual Java native initialization changed')
    if 'JNI_OnLoad_lwjgl' in texts['registry']:raise ValueError('Unexpected completed LWJGL registry route')
    report={'schema':1,'status':'audited_next_java_integration','sourceVersion':build['sourceVersion'],
        'sourceCommit':build['sourceCommit'],'inputs':[binding(__file__),binding(build_path),binding(runtime_path),
            native,*[binding(path) for path in paths.values()]],
        'javaJarLoadingConsoleReceipt':binding(ROOT/'artifacts/console-launch-1.31-success.json'),
        'actualOrbisOsName':'Orbis','upstreamPlatformAcceptsOrbis':False,
        'memoryClassRequiresRealLibraryInitialization':True,'coreStaticOnLoadRouteAvailable':False,
        'coreJniExportsCompiled':len([name for name in build['nativeExports'] if name.startswith('Java_')]),
        'existingOrbisModuleBackend':True,'javaPlatformIntegrated':False,'completeLwjglRuntime':False,
        'nextSteps':[
            'Add an explicit Orbis Java platform/library route while retaining truthful Orbis properties.',
            'Bind the real compiled LWJGL core JNI exports and renamed typed JNI_OnLoad_lwjgl hook to the private VM registry.',
            'Execute actual 3.3.1 MemoryUtil allocation, direct buffers, JNI references and TLS through Java on hardware.',
            'Bind Java GL calls to OSMesa and VideoOut, then add GLFW controller/window and audio backends.'
        ],'nativePlay':False,'scope':'Read-only audit of pinned production sources and existing hash-bound native archive. No Java platform patch, static registry change or new console execution is claimed.'}
    target=ROOT/'artifacts/lwjgl-java-integration-audit.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'nativeJniExports':report['coreJniExportsCompiled'],'report':str(target)}))
if __name__=='__main__':main()
