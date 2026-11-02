"""Prepare a separate EC fixture and one-constant VM image gate; preserve ancestors."""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def put(p,t):
    assert not p.exists(),p
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(t,encoding='utf-8')
def once(t,a,b):
    assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)

t=(ROOT/'native/heap128-v1/build-vm.py').read_text()
t=t.replace('hotspot-heap128-v1.json','hotspot-ec-image-v1.json').replace("'D:/PS4-Java-Builds/hotspot-heap128-v1'","'D:/PS4-Java-Builds/hotspot-ec-image-v1'")
t=once(t,"old=read('hotspot-zipfs-vm-v1.json');session=read('gpu-java-window-build-1.45.json')","old=read('hotspot-heap128-v1.json');session=read('gpu-java-window-build-1.51.json');image=read('java-ec-image-v1.json')\n    assert old['runtimeImage']==image['previousRuntimeImage']\n    for row in image['inputs']:bind(row['path'],row)\n    bind(image['runtimeImage']['path'],image['runtimeImage'])")
start=t.index('    replacements={');end=t.index('    patches=[]',start)
t=t[:start]+"    replacements={'zero-hotspot-primitives.o': [('const uint64_t pinned_image_bytes = '+str(old['imageGateBytes'])+'ULL;', 'const uint64_t pinned_image_bytes = '+str(image['runtimeImage']['bytes'])+'ULL;')]}\n"+t[end:]
t=t.replace('heap-policy-patches.json','ec-image-gate-patches.json').replace('libhotspot-zero-heap128.a','libhotspot-zero-ec-image.a').replace('heap128-vm-link-only.elf','ec-image-vm-link-only.elf')
t=once(t,"changed==sorted(replacements)","changed==sorted(replacements) and len(changed)==1")
start=t.index('    result.update(');end=t.index('    for key in verified:',start)
t=t[:start]+'''    result.update(status='strict_linked_ec_image_gate_preserving_heap128_and_other_members',outputDirectory=str(out),units=units,hotspotArchive=bind(archive),strictLink=bind(elf),previousFeatureBuild=bind(ROOT/'artifacts/hotspot-heap128-v1.json'),preservedTargetMembers=509,changedTargetMembers=1,changedMembers=changed,archiveMemberHashes=after,imageGatePatch=bind(patch),runtimeImage=image['runtimeImage'],imageGateBytes=image['runtimeImage']['bytes'],imageBuild=bind(ROOT/'artifacts/java-ec-image-v1.json'),maxHeapMiB=128,maxRamPolicyMiB=256,mappingAuditMaximumMiB=128,metadataLimitsUnchanged=True,javaImageChanged=True,jitEnabled=False,onlyVmSourceChange='Exact modules-image byte count; heap128/RAM256, mapping audit, verifiers, management, signals and all other members preserved',commands=commands,inputs=list(inputs.values()),consoleTested=False,nativePlay=False,scope='Separate510-member Zero VM with one image-size constant changed for source-built platform EC. All509 other members are byte-identical, including128MiB bounded mapping audit. Strict151 link is an ABI check only; new bootstrap/image/hash gate and actual console provider execution remain required.')
'''+t[end:]
t=once(t,"preservedMembers=508","preservedMembers=509")
t=once(t,'"""Build an explicit128MiB Zero research VM, preserving508 of510 current members."""','"""Update only the image byte-count gate; preserve the accepted128MiB Zero VM."""')
ast.parse(t);put(HERE/'build-vm.py',t)

t=(ROOT/'native/ec-source-v1/EcProviderReference.java').read_text()
t=t.replace('EcProviderReference','EcRuntimeProbe')
t=once(t,'    public static void main(String[] args) throws Exception {','''    public static int run() throws Exception {
        // No fallback: missing target provider is an explicit probe failure.
        return exercise(SecureRandom.getInstance("NativePRNGNonBlocking", "SUN"), "NativePRNGNonBlocking");
    }
    static int exercise(SecureRandom random, String expectedAlgorithm) throws Exception {
        checks = 0;''')
start=t.index('        // The host reference');end=t.index('        KeyPairGenerator ec',start)
t=t[:start]+'''        check(provider.getClass().getClassLoader() == ClassLoader.getPlatformClassLoader());
        check(ModuleLayer.boot().findModule("jdk.crypto.ec").isPresent());
        check(random.getAlgorithm().equals(expectedAlgorithm));
        check(random.getProvider().getName().equals("SUN"));
'''+t[end:]
t=once(t,'        check(checks == 22);\n        System.out.println("SOURCE_EC_HOST_CHECKS " + checks);','        return checks;')
t=t.replace('/** Source-provider host reference. No network, credentials or target RNG claim. */','/** Bounded functional EC probe. No network, credentials, secret logging or entropy-strength claim. */')
put(HERE/'EcRuntimeProbe.java',t)
t=(ROOT/'native/zipfs-source-v1/session.cpp').read_text().replace('zipfs','ec').replace('Zipfs','Ec').replace('ZIPFS','EC').replace('!=32','!=26')
put(HERE/'session.cpp',t)

# Execute the real generated gate bodies with both old and new image metadata.
t=(ROOT/'native/heap128-v1/test-policy.py').read_text()
t=t.replace('heap128-policy-reference-v1','ec-image-gate-reference-v1')
t=once(t,"build=read('hotspot-heap128-v1.json');old=read('hotspot-zipfs-vm-v1.json')","build=read('hotspot-ec-image-v1.json');old=read('hotspot-heap128-v1.json')")
t=once(t,"assert build['changedTargetMembers']==2 and build['preservedTargetMembers']==508","assert build['changedTargetMembers']==1 and build['preservedTargetMembers']==509")
t=once(t,"[('old',old,32,128),('new',build,128,256)]","[('old',old,128,256),('new',build,128,256)]")
t=once(t,"str(build['imageGateBytes'])","str(report['imageGateBytes'])")
t=once(t,"str(build['imageGateBytes']-1)","str(report['imageGateBytes']-1)")
start=t.index('    # Preserve the existing canary');end=t.index('    target.write_text',start)
t=t[:start]+'''    inherited=read('heap128-policy-reference-v1.json')
    assert inherited['mappingChecks']>0 and inherited['windowsPageProtectionExecuted']
    result=dict(schema=1,status='passed_exact_ec_image_gate_bodies',build=bind(ROOT/'artifacts/hotspot-ec-image-v1.json'),previousHeapPolicy=bind(ROOT/'artifacts/heap128-policy-reference-v1.json'),gates=gates,imageSizes=[old['imageGateBytes'],build['imageGateBytes']],mappingBodyUnchanged=True,sourceBodiesExecuted=True,nativeDependenciesInjected=True,consoleTested=False,javaExecuted=False,inputs=list(inputs.values()),commands=commands,scope='Actual old/new os::init_2 and runtime-configuration bodies retain failure/ordering and20 RAM/heap cases each, bound to each actual image size. Mapping body/archive member unchanged from previously executed canary and real-page checks. No Orbis image, EC, TLS or game execution result.')
'''+t[end:]
t=once(t,",mappingChecks=mapping_checks","")
ast.parse(t);put(HERE/'test-image-gate.py',t)
print('Prepared EC fixture, JNI wrapper, one-constant VM build and gate-body tests.')
