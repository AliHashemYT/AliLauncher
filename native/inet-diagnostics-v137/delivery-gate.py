"""Prove1.37's narrow native delta, then retain the actual historical XML proof."""
import importlib.util,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
FIELDS=('inetRuntimeBuild','inetPreviousSession','inetPatch')
def validate(report,embedded,session,verify,require,payload_manifest):
    def binding(p):
        import hashlib
        p=Path(p).resolve()
        with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        return dict(path=str(p),bytes=p.stat().st_size,sha256=h)
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    for key in FIELDS:require(report[key]==embedded[key]==session[key],'Address metadata differs: '+key)
    runtime=read(session['inetRuntimeBuild']);old=read(session['inetPreviousSession']);patch=read(session['inetPatch'])
    build=read(runtime['nativeBuild']);reference=read(runtime['nativeReference']);prior=read(runtime['baselineRegistry'])
    require(runtime['baselineSession']==session['inetPreviousSession'] and old['appVersion']=='1.36','Wrong actual address baseline')
    require(runtime['status']=='strict_linked_current_vm_with_seven_address_bindings' and runtime['staticBindings']==4378 and runtime['preservedBindings']==4371 and len(runtime['addedBindings'])==7,'Wrong address binding counts')
    require(runtime['addedFirmwareModule']=='libSceNet.prx' and runtime['addedResolverFirmwareImport']=='sceNetGetDnsInfo','Missing real SDK resolver firmware dependency')
    require(not runtime['hotspotArchiveChanged'] and not runtime['javaImageChanged'] and not runtime['javaFixturesChanged'],'Address port changed VM/image/fixtures')
    require(build['bindingCount']==7 and build['nativeBindings']==runtime['addedBindings'] and build['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962' and not build['javaClassesChanged'],'Wrong pinned address implementation')
    require(reference['build']==runtime['nativeBuild'] and reference['status']=='passed_actual_inet_bodies_with_source_address_classes_and_injected_os' and reference['missingInitRegressionReproduced'] and reference['unchangedXmlFixturePassed'] and reference['actualDesktopJniExecuted'] and reference['osNameApisInjected'] and reference['checks']==41 and [c['mode'] for c in reference['cases']]==[0,1,2,3,4,5,9] and not reference['consoleTested'],'Missing real address regression/failure/cleanup execution')
    for data in (runtime,build,reference):
        for row in data['inputs']:verify(row)
    # All current native dependencies are production objects. Desktop-only
    # shims are retained as source evidence but never linked into the console.
    link=next(c['command'] for c in session['commands'] if '-pie' in c['command'])
    require(link.count(build['archive']['path'])==1 and link.count(runtime['tableObject']['path'])==1 and prior['tableObject']['path'] not in link and link.count('-lSceNet')==1,'Wrong actual address archive/table/firmware inclusion')
    require(not any('reference_fixture' in a or 'inet-reference.dll' in a for a in link),'Desktop reference linked into console')
    def rows(text):
        start=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',start)
        return {name:row for row,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text[start:end],re.M)}
    verify(runtime['tableSource']);verify(runtime['tableObject']);verify(prior['tableSource'])
    before=rows(Path(prior['tableSource']['path']).read_text());after=rows(Path(runtime['tableSource']['path']).read_text())
    require(len(before)==4371 and len(after)==4378 and set(after)-set(before)==set(build['nativeBindings']) and all(after[n]==v for n,v in before.items()),'Address table changes existing bindings')
    allowed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','staticBindings','classLoadLogPath','classLoadLogOption','commands','inputs','scope'}
    for key in old:
        if key not in allowed:require(session[key]==old[key],'Address port changed preserved session field: '+key)
    require(set(session)==set(old)|set(FIELDS),'Unexpected address session fields')
    require(session['staticBindings']==4378 and session['activeJvmArchive']==runtime['hotspotArchive'] and session['runtimeImage']==runtime['runtimeImage'],'Actual runtime differs')
    require(len(patch['sources'])==3,'Address source patch cardinality')
    replacements={}
    for p in patch['sources']:
        verify(p['previous']);verify(p['current'])
        beforetext=Path(p['previous']['path']).read_text();aftertext=Path(p['current']['path']).read_text()
        require(aftertext.replace('1.37','1.36').replace('v137','v136').replace(session['buildId'],old['buildId'])==beforetext,'Source changed beyond identities: '+p['current']['path'])
        a=next(c['command'] for c in old['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==p['previous']['path'])
        b=next(c['command'] for c in session['commands'] if '-c' in c['command'] and c['command'][c['command'].index('-c')+1]==p['current']['path'])
        normalized=[old['outputDirectory'] if s==session['outputDirectory'] else s for s in b]
        normalized[normalized.index('-c')+1]=p['previous']['path'];normalized[normalized.index('-o')+1]=a[a.index('-o')+1]
        require(normalized==a,'Address compilation flags changed')
        replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        p=Path(session['outputDirectory'])/name;q=Path(old['outputDirectory'])/name;verify(binding(p));verify(binding(q));require(p.read_bytes()==q.read_bytes(),'Runtime/JAR preflight header changed')
    previous_actual=read(old['actualAudioRuntimeBuild']);actual=read(session['actualAudioRuntimeBuild'])
    for key in previous_actual:
        if key not in ('status','staticBindings','baselineBindingsPreserved','tableSource','tableObject','strictLink'):
            require(actual[key]==previous_actual[key],'Address runtime changed inherited native component: '+key)
    require(actual['tableSource']==runtime['tableSource'] and actual['tableObject']==runtime['tableObject'] and actual['strictLink']==session['executable'] and actual['inetRuntimeBuild']==session['inetRuntimeBuild'] and actual['addedInetBindings']==build['nativeBindings'],'Address actual runtime binding mismatch')
    replacements[previous_actual['tableObject']['path']]=runtime['tableObject']['path'];replacements[old['executable']['path']]=session['executable']['path']
    expected=[replacements.get(a,a) for a in next(c['command'] for c in old['commands'] if '-pie' in c['command'])]
    expected.insert(expected.index(session['activeJvmArchive']['path']),build['archive']['path']);expected.insert(expected.index('-lSceMouse')+1,'-lSceNet')
    require(expected==link,'Link changed beyond address registry/archive/Net dependency and identities')
    require(session['sessionObjects']==[binding(replacements.get(r['path'],r['path'])) for r in old['sessionObjects']],'Native session object set changed')
    # Apply the immutable1.36 XML/source preservation validator to its actual
    # package. This is a source proof only, never a relabelled console success.
    package=read(binding(ROOT/'artifacts/gpu-java-package-1.36.json'));meta=read(package['embeddedMetadata']);manifest=read(package['embeddedBuildManifest'])
    gatepath=ROOT/'native/xml-diagnostics-v136/delivery-gate.py';verify(binding(gatepath));spec=importlib.util.spec_from_file_location('preserved136_xml_gate',gatepath);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(package,meta,old,verify,require,manifest)
    for relative,row in old['xmlPayloads'].items():
        require(report['runtimePayloads'][relative]['originalCompiledBinding']==row and payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==row['sha256'],'Original XML fixture bytes changed')
