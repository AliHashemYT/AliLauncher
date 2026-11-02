"""Verify rejected1.48 and the exact initialized-network repair candidate."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('networkPrerequisiteReference','networkPrerequisiteSource','networkPrerequisiteObject','networkPrerequisitePayloads','networkPrerequisitePreviousSession','networkPrerequisitePatch','networkDnsExpectedChecks','networkNativePrngExpectedChecks')

def validate(report,rows,binding,require):
    def verify(row):
        path=Path(row['path']).resolve()
        if path in rows:require(rows[path]==row,'Conflicting setup input '+str(path))
        else:require(binding(path)==row,'Changed setup input '+str(path));rows[path]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(name):return read(binding(ROOT/'artifacts'/name))
    verify(binding(__file__))
    historical=artifact('gpu-java-package-1.48.json');old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    path=ROOT/'native/gpu/window-delivery-v148/network_gates.py';verify(binding(path))
    spec=importlib.util.spec_from_file_location('preserved148_network_delta',path);previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);previous.validate(historical,rows,binding,require)
    rejected=artifact('gpu-window-console-1.48-partial.json')
    require(rejected['status']=='network_prerequisite_run_incomplete_or_rejected' and rejected['buildId']==old['buildId'] and rejected['userReportedCrash'] and not rejected['fullCombinedSuccess'] and rejected['lastTraceRecord']=={'javaStage':'Java DNS invoke'},'Wrong actual preceding crash')
    verify(rejected['consoleReceipt']);verify(rejected['delivery'])
    for row in rejected['rawRecords']:verify(row)
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'Setup metadata mismatch '+key)
    require(session['appVersion']=='1.49' and session['networkPrerequisitePreviousSession']==historical['sessionReport'],'Wrong network setup predecessor')
    ref=read(session['networkPrerequisiteReference']);patch=read(session['networkPrerequisitePatch']);delta=read(ref['sourceDelta'])
    require(ref['status']=='compiled_target_network_prerequisites_and_checked_host_jni' and ref['caseCount']==len(ref['cases'])==19 and ref['nativeNetworkPoolBytes']==262144 and ref['nativeNetworkStartupInjected'] and ref['nonzeroInitPreventsDns'] and ref['poolDestroyReturnType']=='void' and not ref['nativeNetTermCalled'] and not ref['consoleTested'] and not ref['fallbackRandomAllowed'],'Missing actual setup/failure host cases')
    require(session['networkPrerequisiteSource']==ref['sessionSource'] and delta['current']==ref['sessionSource'] and delta['previous']==old['networkPrerequisiteSource'] and delta['nativeSetup']==ref['nativeNetworkSource'] and delta['newFirmwareApis']==['sceNetInit','sceNetPoolCreate','sceNetPoolDestroy'] and not delta['upstreamResolverChanged'] and not delta['javaFixtureChanged'] and not delta['nonzeroInitCodeAccepted'] and not delta['globalNetTermCalled'],'Unexpected native component edit policy')
    for row in ref['inputs']:verify(row)
    for key in ('probeJar','reproducedProbeJar','nativeNetworkSource','sourceDelta'):verify(ref[key])
    require(ref['probeJar']==old['networkPrerequisitePayloads']['runtime/ps4-network-prerequisites.jar'] and all(ref['probeJar'][key]==ref['reproducedProbeJar'][key] for key in ('bytes','sha256')),'Existing Java fixture changed')
    require(session['networkPrerequisitePayloads']==old['networkPrerequisitePayloads'] and session['networkDnsExpectedChecks']==8 and session['networkNativePrngExpectedChecks']==12,'Network Java scope changed')
    normal=artifact('network-setup-source-normalization-v2.json');verify(normal['previous']);verify(normal['current'])
    require(normal['status']=='verified_random_device_source_differs_only_in_text_line_endings' and normal['normalizedTextEqual'] and Path(normal['previous']['path']).read_text()==Path(normal['current']['path']).read_text() and normal['current']==ref['randomDeviceSource'],'Random-device logic changed')
    failed=artifact('network-setup-host-wrapper-failed-v2.json');verify(failed['recipe']);verify(failed['log'])
    require(failed['status']=='host_wrapper_compile_failed_missing_sdk_type_include' and not failed['productionSourceChanged'],'Lost host wrapper failure scope')
    grammar=artifact('network-prerequisites-receipt-reference-v149.json')
    require(grammar['status']=='passed_network_prerequisite_component_receipt_failures' and grammar['checks']==248 and grammar['validator']==binding(Path(__file__).parent/'record.py') and not grammar['completeHardwareReceiptConstructed'] and not grammar['consoleTested'],'Missing new setup receipt failure cases')
    for row in grammar['inputs']:verify(row)
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','classLoadLogPath','classLoadLogOption','commands','inputs','scope','networkPrerequisiteReference','networkPrerequisiteSource','networkPrerequisiteObject','networkPrerequisitePreviousSession','networkPrerequisitePatch'}
    require(set(session)==set(old),'Unexpected session metadata shape')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed accepted component '+key)
    require(len(patch['sources'])==3 and patch['componentDelta']==ref['sourceDelta'],'Wrong setup patch coverage')
    replacements={old['networkPrerequisiteObject']['path']:session['networkPrerequisiteObject']['path']}
    def normalized_compile(previous_source,current_source):
        before=next(row['command'] for row in old['commands'] if '-c' in row['command'] and row['command'][row['command'].index('-c')+1]==previous_source)
        after=next(row['command'] for row in session['commands'] if '-c' in row['command'] and row['command'][row['command'].index('-c')+1]==current_source)
        normalized=[old['outputDirectory'] if part==session['outputDirectory'] else part for part in after]
        normalized[normalized.index('-c')+1]=before[before.index('-c')+1];normalized[normalized.index('-o')+1]=before[before.index('-o')+1]
        require(normalized==before,'Changed compiler policy');return before[before.index('-o')+1],after[after.index('-o')+1]
    for item in patch['sources']:
        verify(item['previous']);verify(item['current'])
        require(Path(item['previous']['path']).parent==Path(old['outputDirectory']),'Wrong identity source ancestor')
        text=Path(item['previous']['path']).read_text().replace('1.48','1.49').replace('v148','v149').replace(old['buildId'],session['buildId'])
        require(text==Path(item['current']['path']).read_text(),'Unexpected bootstrap/main/fault edit')
        before,after=normalized_compile(item['previous']['path'],item['current']['path']);replacements[before]=after
    before,after=normalized_compile(old['networkPrerequisiteSource']['path'],session['networkPrerequisiteSource']['path'])
    require(before==old['networkPrerequisiteObject']['path'] and after==session['networkPrerequisiteObject']['path'],'Wrong replaced network object');verify(session['networkPrerequisiteObject'])
    actual=read(session['actualAudioRuntimeBuild']);before=read(old['actualAudioRuntimeBuild'])
    require(actual==dict(before,strictLink=session['executable']) and session['actualAudioRuntimeBuild']==session['actualGlfwRuntimeBuild'],'Changed underlying runtime')
    replacements[old['executable']['path']]=session['executable']['path']
    require(next(row['command'] for row in session['commands'] if '-pie' in row['command'])==[replacements.get(part,part) for part in next(row['command'] for row in old['commands'] if '-pie' in row['command'])],'Changed link beyond the four replacement objects')
    require(session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']],'Unexpected session object change')
    require(report['runtimeLayout']==historical['runtimeLayout'] and set(report['runtimePayloads'])==set(historical['runtimePayloads']),'Runtime layout changed')
    for name,row in historical['runtimePayloads'].items():require(report['runtimePayloads'][name]['originalCompiledBinding']==row['originalCompiledBinding'],'Changed existing Java payload '+name)
    compiled=artifact('gpu-stb-session-link-reference-1.49.json');final=artifact('network-setup-final-reference-v149.json')
    require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Missing final JNI/CFG proof')
    require(final['status']=='passed_actual_scenet_setup_import_and_call_retention' and final['sourceExecutable']==session['executable'] and final['newUndefinedImports']==['sceNetInit','sceNetPoolCreate','sceNetPoolDestroy'] and final['priorUndefinedImportsPreserved'] and final['oldVmImageAndJavaPayloadsPreserved'] and not final['globalNetTermImported'] and not final['consoleTested'],'Wrong final setup ABI/call retention')
    for data in (compiled,final):
        for row in data['inputs']:verify(row)
    require(session['workerDeadlineSeconds']==120 and report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'],'Lost deadline/license scope')
