"""Validate the unchanged real historical package, then the exact native-only delta."""
import importlib.util,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('mutationRuntimeBuild','mutationPreviousSession','mutationPatch')
def validate(report,rows,binding,require):
    def verify(row):
        path=Path(row['path']).resolve()
        if path in rows:require(rows[path]==row,'Conflicting mutation input: '+str(path))
        else:require(binding(path)==row,'Changed mutation input: '+str(path));rows[path]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(name):return read(binding(ROOT/'artifacts'/name))
    verify(binding(__file__))
    session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    for key in FIELDS:require(report[key]==embedded[key]==session[key],'Mutation metadata differs: '+key)
    old=read(session['mutationPreviousSession']);runtime=read(session['mutationRuntimeBuild']);patch=read(session['mutationPatch'])
    require(old['appVersion']=='1.42' and session['appVersion']=='1.43' and old['staticBindings']==4417 and session['staticBindings']==runtime['staticBindings']==4423,'Wrong mutation/session identity')
    require(runtime['status']=='strict_linked_current_zipfs_vm_with_six_mutation_bindings' and runtime['preservedBindings']==4417 and runtime['baselineSession']==session['mutationPreviousSession'] and len(runtime['addedBindings'])==6,'Wrong mutation runtime scope')
    require(all(runtime[key] is False for key in ('libcChanged','compatArchiveChanged','hotspotArchiveChanged','javaImageChanged','firmwareModulesChanged','consoleTested','nativePlay')) and runtime['kernelLstatResolvedAtRuntime'] is True,'Unapproved runtime/firmware alteration or target claim')
    native=read(runtime['nativeBuild']);reference=read(runtime['nativeReference'])
    require(native['bindingCount']==6 and native['metadataBytes']==120 and native['metadataFields']==14 and not native['libcChanged'] and not native['compatArchiveChanged'] and not native['upstreamBodiesCopied'],'Wrong native ABI/scope')
    require(reference['status']=='passed_production_backend_kernel_decoder_and_actual_desktop_jni' and reference['checks']==425 and reference['build']==runtime['nativeBuild'] and reference['actualDesktopJniExecuted'] and reference['sourceBuiltUnixAttributeClasses'] and reference['kernelApiProductionBodyExecutedWithInjectedCalls'] and reference['realWindowsFilesystemLifecycle'] and not reference['consoleTested'] and not reference['kernelLstatHardwareVerified'],'Missing actual JNI/resolver/error reference')
    require(runtime['addedBindings']==native['nativeBindings'] and runtime['nativeArchives']==[native['archive']],'Native archive/binding mismatch')
    for data in (runtime,native,reference):
        for row in data['inputs']:verify(row)
    for row in [native['archive'],runtime['tableSource'],runtime['tableObject'],runtime['strictLink']]:verify(row)
    expected_methods={'mkdir0':'(JI)V','rmdir0':'(J)V','unlink0':'(J)V','rename0':'(JJ)V','chmod0':'(JI)V','lstat0':'(JLsun/nio/fs/UnixFileAttributes;)V'}
    require({r['method']:r['descriptor'] for r in native['jniMethods']}==expected_methods,'Wrong JNI declarations')
    require(runtime['hotspotArchive']==session['activeJvmArchive']==old['activeJvmArchive'] and runtime['runtimeImage']==session['runtimeImage']==old['runtimeImage'],'VM or Java image changed')
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','staticBindings','classLoadLogPath','classLoadLogOption','commands','inputs','scope'}
    require(set(session)==set(old)|set(FIELDS),'Unexpected session fields')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed preserved session field: '+key)
    require(len(patch['sources'])==3,'Wrong identity source count');replacements={}
    for item in patch['sources']:
        verify(item['previous']);verify(item['current'])
        original=Path(item['previous']['path']).read_text();current=Path(item['current']['path']).read_text()
        require(current.replace('1.43','1.42').replace('v143','v142').replace(session['buildId'],old['buildId'])==original,'Changed workload beyond build identity')
        a=next(x['command'] for x in old['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==item['previous']['path'])
        b=next(x['command'] for x in session['commands'] if '-c' in x['command'] and x['command'][x['command'].index('-c')+1]==item['current']['path'])
        normalized=[old['outputDirectory'] if arg==session['outputDirectory'] else arg for arg in b]
        normalized[normalized.index('-c')+1]=a[a.index('-c')+1];normalized[normalized.index('-o')+1]=a[a.index('-o')+1]
        require(normalized==a,'Identity source compile flags changed');replacements[a[a.index('-o')+1]]=b[b.index('-o')+1]
    for name in ('zero_probe_inputs.h','gpu_stb_core_inputs.h'):
        before=Path(old['outputDirectory'])/name;after=Path(session['outputDirectory'])/name;verify(binding(before));verify(binding(after));require(before.read_bytes()==after.read_bytes(),'Runtime identity header changed')
    actual=read(session['actualAudioRuntimeBuild']);previous=read(old['actualAudioRuntimeBuild'])
    allowed={'status','staticBindings','baselineBindingsPreserved','tableSource','tableObject','strictLink'}
    for key in previous:
        if key not in allowed:require(actual[key]==previous[key],'Preserved native runtime changed: '+key)
    require(set(actual)==set(previous)|{'mutationRuntimeBuild','addedMutationBindings'} and actual['mutationRuntimeBuild']==session['mutationRuntimeBuild'] and actual['addedMutationBindings']==runtime['addedBindings'] and actual['staticBindings']==4423 and actual['baselineBindingsPreserved']==4417 and actual['tableSource']==runtime['tableSource'] and actual['tableObject']==runtime['tableObject'] and actual['strictLink']==session['executable'],'Unexpected expanded runtime delta')
    def table(row):
        verify(row);text=Path(row['path']).read_text();begin=text.index('static const Ps4jvmBuiltinSymbol table[] = {');end=text.index('\n};',begin)
        entries={name:line for line,name in re.findall(r'^\s*(\{"([^\"]+)",[^\n]+\},)\s*$',text[begin:end],re.M)}
        return text,entries
    _,before=table(previous['tableSource']);_,after=table(runtime['tableSource'])
    require(len(before)==4417 and len(after)==4423 and set(after)-set(before)==set(runtime['addedBindings']) and all(after[k]==v for k,v in before.items()),'Actual registry removed or changed prior entries')
    replacements[previous['tableObject']['path']]=runtime['tableObject']['path'];replacements[old['executable']['path']]=session['executable']['path']
    expected=[replacements.get(arg,arg) for arg in next(c['command'] for c in old['commands'] if '-pie' in c['command'])]
    expected.insert(expected.index(old['activeJvmArchive']['path']),native['archive']['path'])
    link=next(c['command'] for c in session['commands'] if '-pie' in c['command'])
    require(link==expected and link.count('-lc')==1 and '--no-undefined' in link and '--allow-multiple-definition' not in link,'Link changes exceed identity/registry/new archive')
    require(session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],'Session object delta differs')
    compiled=artifact('gpu-stb-session-link-reference-1.43-v3.json')
    require(compiled['status']=='passed_actual_gpu_stb_session_link_inspection' and compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4423 and compiled['actualJniPointerRelocationsVerified']==8846,'Actual new executable/registry inspection missing')
    for row in compiled['inputs']:verify(row)
    # Historical validation uses the actual immutable1.42 package, not a
    # relabeled new package or invented successful hardware observation.
    historical=artifact('gpu-java-package-1.42.json');gate_path=ROOT/'native/gpu/window-delivery-v142/stb_gates_zipfs_v1.py';verify(binding(gate_path))
    for row in [*historical['inputs'],*old['inputs']]:verify(row)
    spec=importlib.util.spec_from_file_location('actual_historical142_gate_for143',gate_path);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    gate.validate(historical,rows,binding,require)
    layout=dict(historical['runtimeLayout']);layout['nativeLibraryResolution']='actual4423-entry statically linked built-in registry'
    require(set(report['runtimePayloads'])==set(historical['runtimePayloads']) and report['runtimeLayout']==layout,'Runtime payload set/layout changed beyond new registry count')
    manifest=read(report['embeddedBuildManifest'])
    for name,item in historical['runtimePayloads'].items():
        require(report['runtimePayloads'][name]['originalCompiledBinding']==item['originalCompiledBinding'] and manifest['payloadFilesBeforeManifest'][name]['sha256']==item['originalCompiledBinding']['sha256'],'Runtime fixture changed: '+name)
    require(report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'],'Private dependency-license limitation lost')
