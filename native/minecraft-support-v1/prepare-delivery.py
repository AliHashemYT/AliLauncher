"""Create the next isolated packaging/receiver revision; frozen ancestors stay unchanged."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]

def edit(path,old,new,count=1):
    text=path.read_text()
    if old not in text and new in text:return
    assert text.count(old)==count,(str(path),old,text.count(old))
    path.write_text(text.replace(old,new))

def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        src=ROOT/('native/gpu/'+name+'-v131');dst=ROOT/('native/gpu/'+name+'-v132')
        if dst.exists():continue
        dst.mkdir()
        for p in src.iterdir():
            if p.is_file():
                target=dst/p.name
                if p.suffix in ('.py','.md'):
                    target.write_text(p.read_text().replace('1.31','1.32').replace('v131','v132'))
                else:shutil.copyfile(p,target)
    here=ROOT/'native/gpu/window-delivery-v132'
    edit(here/'freeze_inputs.py','1.30','1.31',3)
    edit(here/'test-freeze.py','1.30','1.31',3)
    edit(ROOT/'native/gpu/audio-v132/build.py','native/legacy-verifier-v1/build-session.py','native/minecraft-support-v1/build-session.py')
    fields="'supportReference','supportSessionReference','supportObjectBuild','supportSource','supportObject','supportPayloads','supportProbeJar','supportLibraryCount','supportAddedLibraryCount','supportExpectedMask','supportExpectedChecks','nettyAllocationPolicy'"
    p=here/'package.py'
    edit(p,"'minecraftExpectedChecks')","'minecraftExpectedChecks',"+fields+")")
    edit(p,"files.update(self.session['minecraftPayloads'])","files.update(self.session['minecraftPayloads'])\n        require(len(self.session['supportPayloads'])==14 and not set(files)&set(self.session['supportPayloads']),'Support fixture payload set/overlap')\n        files.update(self.session['supportPayloads'])")
    edit(p,"'runtimeFileCount':32","'runtimeFileCount':46")
    edit(p,"('native/legacy-verifier-v1'","('native/minecraft-support-v1','native/gpu/stb-receipt-v131','native/legacy-verifier-v1'")
    anchor="        self.report.update(minecraftNoticesBuild=row,privateFixturePackage=True,publicBinaryRedistributionReady=False)"
    edit(p,anchor,anchor+"\n        support,support_row=self.read_report('minecraft-support-notices-v1.json')\n        require(support['libraryCount']==13 and support['publicBinaryRedistributionReady'] is False,'Support fixture notice scope')\n        self.report['supportNoticesBuild']=support_row\n        for relative,item in support['payloads'].items():\n            require(relative.startswith('notices/minecraft-support/') and '..' not in Path(relative).parts,'Support notice path')\n            self.stage_copy(item['path'],relative,item['sha256'])")
    edit(p,"'minecraftNoticesBuild':self.report['minecraftNoticesBuild']","'supportNoticesBuild':self.report['supportNoticesBuild'],'minecraftNoticesBuild':self.report['minecraftNoticesBuild']")
    edit(p,'This revision adds the actual upstream legacy verifier through a static resolver for original old-format JOML bytecode; production verification stays enabled and original JARs are unchanged.','This revision retains the working static legacy verifier and adds13 official support libraries with35 bounded assertions (76 combined), after41 original assertions. Authlib profile values, DataFixerUpper codecs, ICU text, in-memory compression, embedded Netty channels and URI/options utilities are tested; no authentication, sockets, HTTP, filesystem extraction or Minecraft startup is attempted. Netty uses explicit heap-only diagnostic allocation. Production verification stays enabled and original JARs are unchanged.')
    p=here/'stage.py'
    edit(p,"runtime_targets.update(report['minecraftPayloads'])","runtime_targets.update(report['minecraftPayloads'])\n    require(len(report['supportPayloads'])==14 and not runtime_targets&set(report['supportPayloads']),'Support runtime payload overlap/count')\n    runtime_targets.update(report['supportPayloads'])")
    edit(p,'len(runtime_targets)==32','len(runtime_targets)==46')
    edit(p,'Exact thirty-two Java runtime payloads required','Exact forty-six Java runtime payloads required')
    edit(p,"'minecraftNoticesBuild':report['minecraftNoticesBuild']","'supportNoticesBuild':report['supportNoticesBuild'],'minecraftNoticesBuild':report['minecraftNoticesBuild']")
    p=here/'record.py'
    edit(p,'native/gpu/stb-delivery-v123/stb_receipt.py','native/gpu/stb-receipt-v131/stb_receipt.py')
    edit(p,'gpu-stb-receipt-reference-1.23.json','gpu-stb-receipt-reference-1.31-v2.json')
    edit(p,"gate['stbNegativeChecks']>=392","gate['stbNegativeChecks']>=404")
    edit(p,"'minecraftExpectedChecks','managementImageBuild'","'minecraftExpectedChecks','supportNoticesBuild',"+fields+",'managementImageBuild'")
    edit(p,'    validate_minecraft_success(row,operations)','    validate_minecraft_success(row,operations)\n    validate_support_success(row,operations)')
    edit(p,"    old.pop('minecraftLibraries',None)","    old.pop('minecraftLibraries',None)\n    old.pop('minecraftSupport',None)")
    text=p.read_text();start=text.index('def minecraft_summary(');end=text.index('\ndef management_summary(',start)
    support=text[start:end].replace('minecraft_summary','support_summary').replace('validate_minecraft_success','validate_support_success').replace('minecraftLibraries','minecraftSupport').replace('Minecraft library','Minecraft support').replace('Minecraft libraries','Minecraft support').replace('==8','==6').replace("['']*8","['']*6").replace('==255','==63').replace('==41','==35').replace("'Java management local frame end'","'Java Minecraft libraries local frame end'")
    text=text[:end]+'\n'+support+text[end:];p.write_text(text)
    edit(p,"    libraries = minecraft_summary(value.pop('minecraftLibraries', None))","    libraries = minecraft_summary(value.pop('minecraftLibraries', None))\n    support = support_summary(value.pop('minecraftSupport', None))")
    edit(p,"    result['minecraftLibraries'] = libraries","    result['minecraftLibraries'] = libraries\n    result['minecraftSupport'] = support")
    edit(p,"'minecraftLibrariesVerified':passed","'minecraftSupportVerified':passed,'minecraftLibrariesVerified':passed")
    p=here/'schema-reference.py'
    edit(p,"    reject(lambda:r.summary(json.dumps(v).encode()","    v['minecraftSupport']=dict(code=0,result=63,checks=35,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='',failureTypes=['']*6)\n    reject(lambda:r.summary(json.dumps(v).encode()")
    text=p.read_text();start=text.index('    library_start=checks');end=text.index('    # Exercise only framing/typing',start)
    support=text[start:end].replace('library_start','support_start').replace('library_checks','support_checks').replace('r.minecraft_summary','r.support_summary').replace('r.validate_minecraft_success','r.validate_support_success').replace('minecraftLibraries','minecraftSupport').replace('Minecraft library','Minecraft support').replace('Minecraft libraries','Minecraft support').replace('result=255,checks=41','result=63,checks=35').replace("['']*8","['']*6").replace("['']*7","['']*5").replace("['']*9","['']*7").replace("('result',254)","('result',62)").replace("('checks',40)","('checks',34)").replace("'Java management local frame end'","'Java Minecraft libraries local frame end'")
    text=text[:end]+support+text[end:];p.write_text(text)
    edit(p,'gpu-stb-receipt-reference-1.23.json','gpu-stb-receipt-reference-1.31-v2.json')
    edit(p,"stb['negativeChecks']>=392","stb['negativeChecks']>=404")
    edit(p,'minecraftLibraryNegativeChecks=library_checks,','minecraftLibraryNegativeChecks=library_checks,minecraftSupportNegativeChecks=support_checks,')
    p=here/'stb_gates.py'
    edit(p,"report['runtimeLayout']['runtimeFileCount']==32","report['runtimeLayout']['runtimeFileCount']==46")
    edit(p,'gpu-trace-regression-reference-1.32.json','gpu-trace-regression-reference-1.31.json')
    edit(p,"'ps4java_gpu_java_minecraft_libraries','ps4java_gpu_java_window'","'ps4java_gpu_java_minecraft_libraries','ps4java_gpu_java_minecraft_support','ps4java_gpu_java_window'")
    with p.open('a') as f:f.write('''
    support=read('minecraft-support-reference-v1.json')
    support_session=read('minecraft-support-session-reference-v1.json')
    support_object=read('minecraft-support-orbis-object-v1.json')
    require(support['status']=='passed_actual_minecraft_support_host_reference' and support['libraryCount']==28 and support['addedLibraryCount']==13 and support['expectedMask']==63 and support['expectedChecks']==35 and support['existingCombinedChecks']==76 and support['heapBytes']==33554432,'Wrong support library host scope')
    require(support_session['status']=='passed_actual_minecraft_support_jni_session_reference' and len(support_session['cases'])==10 and support_session['localFramesClosed'] and support_session['repeatedInvocationRejected'] and support_session['exceptionMessageExcluded'] and not support_session['actualTargetCodeExecuted'],'Wrong support JNI reference scope')
    require(support_object['status']=='compiled_actual_minecraft_support_orbis_jni_object' and support_object['sessionSource']==support_session['sessionSource']==session['supportSource'],'Support target/host source differs')
    for key in ('''+fields+'''):
        require(report[key]==embedded[key]==session[key],'Support metadata differs: '+key)
    require(session['supportReference']==binding(ROOT/'artifacts/minecraft-support-reference-v1.json') and session['supportSessionReference']==binding(ROOT/'artifacts/minecraft-support-session-reference-v1.json') and session['supportObjectBuild']==binding(ROOT/'artifacts/minecraft-support-orbis-object-v1.json'),'Support reference identity differs')
    expected_support={'runtime/ps4-minecraft-support-probe.jar':support['probeJar']}
    for entry in support['libraries']:
        item=entry['file']
        if entry['name'] not in {e['name'] for e in libraries['libraries']}:expected_support['runtime/minecraft-libs/'+Path(item['path']).name]=item
    require(len(expected_support)==14 and session['supportPayloads']==expected_support and not set(expected_support)&set(expected_payloads),'Support payload set differs')
    for relative,item in expected_support.items():
        verify(item)
        require(report['runtimePayloads'][relative]['originalCompiledBinding']==item,'Support runtime bytes differ: '+relative)
        require('check_file("/app0/'+relative+'",'+str(item['bytes'])+',"'+item['sha256']+'"' in source and '/app0/'+relative in source.split('"-Djava.class.path=',1)[1].split('"',1)[0],'Support preflight/classpath missing: '+relative)
    require(link.count(session['supportObject']['path'])==1 and source.count('ps4java_gpu_java_minecraft_support(env,stage)')==1 and source.index('ps4java_gpu_java_minecraft_libraries(env,stage)')<source.index('ps4java_gpu_java_minecraft_support(env,stage)')<source.index('ps4java_gpu_java_window(env)'),'Support object/session order differs')
    require(all(source.count('"'+option+'"')==1 for option in ('-Dio.netty.noUnsafe=true','-Dio.netty.noPreferDirect=true','-Xmx32m')),'Bounded diagnostic allocation policy differs')
    support_notices=read('minecraft-support-notices-v1.json')
    require(support_notices['libraryReference']==session['supportReference'] and support_notices['libraryCount']==13 and not support_notices['publicBinaryRedistributionReady'] and report['supportNoticesBuild']==embedded['supportNoticesBuild']==binding(ROOT/'artifacts/minecraft-support-notices-v1.json'),'Support notice identity/scope differs')
    for relative,item in support_notices['payloads'].items():
        verify(item);require(payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==item['sha256'],'Missing support notice: '+relative)
''')
    p=ROOT/'native/gpu/stb-runtime-v132/test-session-link-v2.py'
    edit(p,"'ps4java_gpu_java_minecraft_libraries', 'ps4java_gpu_java_window'","'ps4java_gpu_java_minecraft_libraries', 'ps4java_gpu_java_minecraft_support', 'ps4java_gpu_java_window'")
    for old,new in [("events[row['address']] = 5","events[row['address']] = 6"),('== [0, 1, 2, 3, 4, 5]','== [0, 1, 2, 3, 4, 5, 6]'),('if event == 5:','if event == 6:'),('b.require(5 in destruction','b.require(6 in destruction'),('if event < 5 else','if event < 6 else')]:edit(p,old,new)
    src=ROOT/'native/legacy-verifier-v1/test-link.py';dst=ROOT/'native/minecraft-support-v1/test-verifier-link.py'
    assert not dst.exists();dst.write_text(src.read_text().replace('1.31','1.32'))
    doc=ROOT/'docs/native-gpu-stb-1.32.md';assert not doc.exists()
    doc.write_text('''# GPU1.32: actual Minecraft support-library integration

Accepted baseline: GPU1.31, run1753927, with its original collector rejection
retained and independently corrected bound-only replay. This candidate adds
13 official support JARs and35 assertions after the unchanged41 assertions.
Six groups cover DFU codecs, ICU text, Authlib profile values, in-memory
compression, embedded Netty codec channels, and CLI/URI utilities. No network,
login, ownership, archive extraction, game entry or Fabric execution is tested.

Java17Zero,510 VM members,4347 JNI bindings, the source-built four-module image,
native Zink/RADV GPU, font/image, polling and audio/destruction remain. Heap is
32MiB; Netty diagnostics explicitly disable unsafe/direct buffer preference.
The JVM invocation order and final ELF pointers are independently inspected.
The corrected STB leaf and outer trace framing both use65536-line bounds within
the unchanged2MiB byte cap. Incomplete/malformed evidence still fails closed.

PC evidence is not console success. Package/run UUID, full-file SHA256, raw
logs and cleanup checks must bind a successful hardware result. Private test
fixtures preserve embedded notices; unresolved licensing and historical source
provenance remain explicit. No public binary redistribution clearance, clean
whole-source reproducibility, gameplay, JIT, shader or performance claim.
No remote control and no repeated physical input exercise.
''')
    (here/'README.md').write_text(doc.read_text())
    print('Created isolated1.32 packaging, receiver, gates and final-ELF checks.')

if __name__=='__main__':main()
