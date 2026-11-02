"""Explicit Orbis platform/static scope and JNI route for authentic3.4.3.
Do not disable multi-release globally or change Minecraft's own bytecode.
Only the LWJGL3.4.3 core JNI/Upcalls25 overrides use its upstream JNI variants.
"""
from common import *
import zipfile,re
pin=json.loads((HERE/'lwjgl343-source.lock.json').read_text(encoding='utf8'));source=Path(pin['sourceDirectory']);out=output('lwjgl343-java')
core=source/'modules/lwjgl/core/src/main/java/org/lwjgl/system';commands=[]
jars={x['coordinate'].split(':')[1]:Path(x['local']['path']) for x in pin['javaArtifacts']}
for row in pin['javaArtifacts']:assert bind(row['local']['path'])==row['local']
annotation=ROOT/'.deps/jspecify-1.0.0.jar'
if not annotation.exists():
    url='https://repo.maven.apache.org/maven2/org/jspecify/jspecify/1.0.0/jspecify-1.0.0.jar'
    sha=out/'annotation.sha256'
    for u,p in [(url+'.sha256',sha),(url,annotation)]:
        r=run(['curl.exe','--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https',
            '--max-time','30','--max-filesize','1048576','--output',p,u],out,p.name,35);commands.append(r);assert not r['exitCode']
    expected=sha.read_text(encoding='ascii').strip();assert re.fullmatch('[0-9a-f]{64}',expected) and bind(annotation)['sha256']==expected
    (HERE/'jspecify.lock.json').write_text(json.dumps(dict(url=url,artifact=bind(annotation),repositorySha256=expected),indent=2)+'\n',encoding='utf8')
else:
    a=json.loads((HERE/'jspecify.lock.json').read_text(encoding='utf8'));assert bind(annotation)==a['artifact']
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
platform=(core/'Platform.java').read_text(encoding='utf8')
platform=once(platform,'    FREEBSD("FreeBSD", "freebsd") {','''    ORBIS("Orbis", "orbis") {
        @Override String mapLibraryName(String name) { return System.mapLibraryName(name); }
    },
    FREEBSD("FreeBSD", "freebsd") {''')
platform=once(platform,'        if (osName.startsWith("Windows")) {','        if (osName.equals("Orbis")) {\n            current = ORBIS;\n        } else if (osName.startsWith("Windows")) {')
library=(core/'Library.java').read_text(encoding='utf8')
needle='''    ) throws UnsatisfiedLinkError {
        if (DEBUG) {'''
library=once(library,needle,'''    ) throws UnsatisfiedLinkError {
        if (Platform.get() == Platform.ORBIS) {
            if (!"lwjgl".equals(name)) throw new UnsatisfiedLinkError("Unported Orbis JNI library: " + name);
            loadLibrary.accept(name);
            return;
        }
        if (DEBUG) {''')
needle='    private static SharedLibrary loadNative(Class<?> context, String module, String name, boolean bundledWithLWJGL, boolean printError) {'
library=once(library,needle,needle+'\n        if (Platform.get() == Platform.ORBIS) return org.lwjgl.system.orbis.OrbisLibrary.open(module, name);')
vk_source=source/'modules/lwjgl/vulkan/src/main/java/org/lwjgl/vulkan/VK.java';vk=vk_source.read_text(encoding='utf8')
vk=once(vk,'        switch (Platform.get()) {','''        switch (Platform.get()) {
            case ORBIS:
                VK = Library.loadNative(VK.class, "org.lwjgl.vulkan", "vulkan");
                break;''')
files=[]
for name,text in [('Platform.java',platform),('Library.java',library),('VK.java',vk)]:
    p=out/name;p.write_text('/* AliLauncher altered Orbis loading; upstream copyright retained. */\n'+text,encoding='utf8');files.append(p)
files.append(HERE/'lwjgl343/OrbisLibrary.java');classes=out/'classes';classes.mkdir()
cp=os.pathsep.join(map(str,[jars['lwjgl'],jars['lwjgl-vulkan'],annotation]))
r=run([JDK/'javac.exe','-source','8','-target','8','-encoding','UTF-8','-implicit:none','-cp',cp,'-d',classes,*files],out,'compile-Orbis-platform-static-scope');commands.append(r);assert not r['exitCode'],r['log']['path']
changed={p.relative_to(classes).as_posix():p.read_bytes() for p in classes.rglob('*.class')};outputs=[]
for module in ['lwjgl','lwjgl-vulkan']:
    with zipfile.ZipFile(jars[module]) as z:entries={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    replacements={n:b for n,b in changed.items() if (n.startswith('org/lwjgl/vulkan/'))==(module=='lwjgl-vulkan')}
    removed=[]
    if module=='lwjgl':
        # Keep Java25's memory backend classes. Use genuine upstream JNI and
        # libffi Upcalls here, not the unported FFM downcall/upcall engine.
        for n in list(entries):
            if n.startswith('META-INF/versions/25/org/lwjgl/system/') and re.match(r'(JNI|Upcalls)(?:\$|\.class)',n.rsplit('/',1)[-1]):removed.append(n);del entries[n]
        for n,b in list(entries.items()):
            if re.fullmatch(r'org/lwjgl/system/(JNI|Upcalls)(?:\$[^/]+)?\.class',n):replacements['META-INF/versions/25/'+n]=b
    entries.update(replacements)
    packaged=out/(module+'-orbis-3.4.3.jar')
    with zipfile.ZipFile(packaged,'w',zipfile.ZIP_DEFLATED) as z:
        for n in sorted(entries):
            i=zipfile.ZipInfo(n,(2026,11,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,entries[n])
    outputs.append(dict(module=module,upstream=bind(jars[module]),jar=bind(packaged),changedEntries=sorted(replacements),removedEntries=removed))
report('lwjgl343-java-port-v1.json',dict(schema=1,status='compiled_explicit_Orbis_JNI_derivatives_not_executed',outputDirectory=str(out),commands=commands,
    sourcePin=bind(HERE/'lwjgl343-source.lock.json'),sources=[bind(p) for p in files],jars=outputs,annotation=bind(annotation),
    platformName='Orbis',memoryBackend='upstream Java25 jdk.internal.misc.Unsafe; export flag required',
    requiredOptions=['--add-exports=java.base/jdk.internal.misc=ALL-UNNAMED','-Dorg.lwjgl.system.allocator=system','-Dorg.lwjgl.system.memoryBackend=unsafe'],
    foreignDowncallsClaimed=False,globalMultiReleaseDisabled=False,java25Ps4Tested=False,minecraftExecuted=False))
