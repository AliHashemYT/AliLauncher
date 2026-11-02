"""PC Java25 executes the exact derivative with official Windows JNI, not PS4."""
from common import *
target=json.loads((ROOT/'artifacts/minecraft263-target-v1.json').read_text(encoding='utf8'))
assert bind(target['rawMetadata']['path'])==target['rawMetadata']
metadata=json.loads(Path(target['rawMetadata']['path']).read_text(encoding='utf8'))
artifact=next(x['downloads']['artifact'] for x in metadata['libraries'] if x['name']=='org.lwjgl:lwjgl:3.4.3:natives-windows')
out=output('lwjgl343-java-reference');commands=[];native=out/'lwjgl343-windows-reference-only.jar'
r=run(['curl.exe','--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https','--max-time','30',
    '--max-filesize',str(artifact['size']),'--output',native,artifact['url']],out,'official-PC-native-only',35);commands.append(r);assert not r['exitCode']
data=native.read_bytes();assert len(data)==artifact['size'] and hashlib.sha1(data).hexdigest()==artifact['sha1']
build=json.loads((ROOT/'artifacts/lwjgl343-java-port-v1.json').read_text(encoding='utf8'))
core=next(x['jar'] for x in build['jars'] if x['module']=='lwjgl');assert bind(core['path'])==core
pin=json.loads((HERE/'lwjgl343-source.lock.json').read_text(encoding='utf8'))
sdl=next(x['local'] for x in pin['javaArtifacts'] if x['coordinate']=='org.lwjgl:lwjgl-sdl:3.4.3');assert bind(sdl['path'])==sdl
cp=os.pathsep.join([str(out),core['path'],sdl['path'],str(native),build['annotation']['path']])
r=run([JDK/'javac.exe','--release','25','-cp',cp,'-d',out,HERE/'lwjgl343/Lwjgl343Reference.java'],out,'compile-reference');commands.append(r);assert not r['exitCode'],r['log']['path']
for mode in ['platform','jni']:
    options=['--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','--enable-native-access=ALL-UNNAMED',
        '-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.system.memoryBackend=unsafe']
    if mode=='platform':options+=['-Dos.name=Orbis']
    r=run([JDK/'java.exe',*options,'-cp',cp,'Lwjgl343Reference',mode],out,'execute-'+mode,60);commands.append(r);assert not r['exitCode'],r['log']['path']
    text=Path(r['log']['path']).read_text(encoding='utf8');assert ('LWJGL343_ORBIS_PLATFORM_REFERENCE_OK' if mode=='platform' else 'LWJGL343_JNI_REFERENCE_OK') in text
report('lwjgl343-java-reference-v1.json',dict(schema=1,status='PC_Java25_actual_derivative_memory_JNI_callback_call_plan_reference_passed',
    outputDirectory=str(out),javaPort=bind(ROOT/'artifacts/lwjgl343-java-port-v1.json'),referenceSource=bind(HERE/'lwjgl343/Lwjgl343Reference.java'),
    commands=commands,officialPCNative=bind(native),officialPCDescriptor=artifact,pcNativeBundledForPs4=False,
    actualOrbisCompiledNativeExecuted=False,physicalPs4Verified=False,minecraftExecuted=False))
