"""Verify rejected1.50 and the exact initialized-network repair candidate."""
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
    historical=artifact('gpu-java-package-1.50.json');old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    path=ROOT/'native/gpu/window-delivery-v150/network_gates.py';verify(binding(path))
    spec=importlib.util.spec_from_file_location('preserved148_network_delta',path);previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);previous.validate(historical,rows,binding,require)
    rejected=artifact('gpu-window-console-1.50-partial.json')
    require(rejected['status']=='network_prerequisite_run_incomplete_or_rejected' and rejected['buildId']==old['buildId'] and rejected['cleanExitUserConfirmed'] and not rejected['userReportedCrash'] and not rejected['fullCombinedSuccess'] and rejected['rawSummary']['networkPrerequisites']['dns']['exceptionType']=='java.net.UnknownHostException' and rejected['rawSummary']['networkPrerequisites']['nativePrng']['result']==12,'Wrong actual preceding crash')
    verify(rejected['consoleReceipt']);verify(rejected['delivery'])
    for row in rejected['rawRecords']:verify(row)
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'Setup metadata mismatch '+key)
    require(session['appVersion']=='1.51' and session['networkPrerequisitePreviousSession']==historical['sessionReport'],'Wrong network setup predecessor')
    ref=read(session['networkPrerequisiteReference']);patch=read(session['networkPrerequisitePatch']);delta=read(ref['sourceDelta'])
    require(ref['status']=='compiled_target_network_prerequisites_and_checked_host_jni' and ref['caseCount']==len(ref['cases'])==21 and ref['nonzeroModulePreventsNetAndDns'] and ref['moduleId']==0x8000001c and ref['nativeNetworkPoolBytes']==262144 and ref['nativeNetworkStartupInjected'] and ref['nonzeroInitPreventsDns'] and ref['poolDestroyReturnType']=='void' and not ref['nativeNetTermCalled'] and not ref['consoleTested'] and not ref['fallbackRandomAllowed'],'Missing actual setup/failure host cases')
    require(session['networkPrerequisiteSource']==ref['sessionSource'] and delta['current']==ref['sessionSource'] and delta['previous']==old['networkPrerequisiteSource'] and delta['nativeSetup']==ref['nativeNetworkSource'],'Wrong policy component source delta')
    require(delta['nativeNetSetupUnchanged'] and ref['nativeNetworkSource']['sha256']==binding(ROOT/'native/network-prerequisites-v3/native_net.hpp')['sha256'] and delta['newFirmwareApis']==[] and not delta['globalNetTermCalled'] and not delta['consoleSystemDnsChanged'] and delta['selectedDnsServers']==['192.168.1.1'] and not delta['upstreamResolverChanged'] and not delta['javaFixtureChanged'],'Unexpected process-DNS edit policy')
    require(ref['selectedDnsServers']==['192.168.1.1'] and ref['hostTargetDnsCallsInjected'] and not ref['hostRealDnsUsesTargetPolicy'] and not ref['consoleSystemDnsChanged'],'Lost host/console DNS separation')
    policy=read(ref['dnsPolicyReference']);router=read(ref['routerObservation'])
    require(policy['status']=='passed_compiled_application_dns_policy_control_flow' and policy['caseCount']==24 and policy['strictIpv4AndCanaries'] and policy['invalidExplicitPolicyFailsClosed'] and policy['singleConfigurationEnforced'] and policy['gaiReturnAndErrnoPreserved'] and not policy['systemSettingsWritten'] and not policy['dnsTransportReimplemented'] and not policy['consoleTested'],'Missing production policy failure cases')
    require(router['selectedServer']=='192.168.1.1' and router['allPositive'] and not router['systemDnsChanged'] and not router['consoleTested'] and not router['credentialsUsed'],'Missing actual PC router observations')
    for item in router['queries']:require(item['positive'] and item['server']=='192.168.1.1','Router query mismatch');verify(item['rawResponse'])
    for item in policy['inputs']:verify(item)
    require(delta['dnsPolicySource']==ref['dnsPolicySource']==policy['source'] and delta['dnsPolicyHeader']==ref['dnsPolicyHeader']==policy['header'],'Policy source binding mismatch')
    correction=artifact('dns-policy-link-option-correction-v1.json');verify(correction['failedRecipe']);verify(correction['failedLog']);require(not correction['productionSourceChanged'] and correction['selectedLinkerOptions']==['--wrap=sceNetGetDnsInfo','--wrap=getaddrinfo'],'Wrong direct-link option correction')
    for row in ref['inputs']:verify(row)
    for key in ('probeJar','reproducedProbeJar','nativeNetworkSource','sourceDelta'):verify(ref[key])
    require(ref['probeJar']==old['networkPrerequisitePayloads']['runtime/ps4-network-prerequisites.jar'] and all(ref['probeJar'][key]==ref['reproducedProbeJar'][key] for key in ('bytes','sha256')),'Existing Java fixture changed')
    require(session['networkPrerequisitePayloads']==old['networkPrerequisitePayloads'] and session['networkDnsExpectedChecks']==8 and session['networkNativePrngExpectedChecks']==12,'Network Java scope changed')
    require(delta['randomDeviceUnchanged'] and ref['randomDeviceSource']['sha256']==binding(ROOT/'native/network-prerequisites-v2/random_device.hpp')['sha256'],'Random device bytes changed')
    grammar=artifact('network-prerequisites-receipt-reference-v151.json')
    require(grammar['status']=='passed_network_prerequisite_component_receipt_failures' and grammar['checks']==365 and grammar['validator']==binding(Path(__file__).parent/'record.py') and not grammar['completeHardwareReceiptConstructed'] and not grammar['consoleTested'],'Missing new setup receipt failure cases')
    for row in grammar['inputs']:verify(row)
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','classLoadLogPath','classLoadLogOption','commands','inputs','scope','networkPrerequisiteReference','networkPrerequisiteSource','networkPrerequisiteObject','networkPrerequisitePreviousSession','networkPrerequisitePatch'}
    require(set(session)==set(old),'Unexpected session metadata shape')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed accepted component '+key)
    require(len(patch['sources'])==3 and patch['componentDelta']==ref['sourceDelta'],'Wrong setup patch coverage')
    selected=patch['applicationDns'];verify(selected['source']);verify(selected['header']);verify(selected['object'])
    require(selected['source']==ref['dnsPolicySource'] and selected['header']==ref['dnsPolicyHeader'] and selected['selectedServers']==['192.168.1.1'] and selected['wrapOptions']==[part.removeprefix('-Wl,') for part in delta['wrapOptions']]==['--wrap=sceNetGetDnsInfo','--wrap=getaddrinfo'],'Wrong compiled process policy/link options')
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
        text=Path(item['previous']['path']).read_text().replace('1.50','1.51').replace('v150','v151').replace(old['buildId'],session['buildId'])
        require(text==Path(item['current']['path']).read_text(),'Unexpected bootstrap/main/fault edit')
        before,after=normalized_compile(item['previous']['path'],item['current']['path']);replacements[before]=after
    before,after=normalized_compile(old['networkPrerequisiteSource']['path'],session['networkPrerequisiteSource']['path'])
    require(before==old['networkPrerequisiteObject']['path'] and after==session['networkPrerequisiteObject']['path'],'Wrong replaced network object');verify(session['networkPrerequisiteObject'])
    actual=read(session['actualAudioRuntimeBuild']);before=read(old['actualAudioRuntimeBuild'])
    require(actual==dict(before,strictLink=session['executable']) and session['actualAudioRuntimeBuild']==session['actualGlfwRuntimeBuild'],'Changed underlying runtime')
    replacements[old['executable']['path']]=session['executable']['path']
    before_policy,after_policy=normalized_compile(old['bootstrapSource']['path'],selected['source']['path']);require(after_policy==selected['object']['path'],'Wrong policy object compilation')
    expected_link=[replacements.get(part,part) for part in next(row['command'] for row in old['commands'] if '-pie' in row['command'])]
    expected_link.insert(expected_link.index(session['networkPrerequisiteObject']['path'])+1,selected['object']['path']);expected_link+=selected['wrapOptions']
    require(next(row['command'] for row in session['commands'] if '-pie' in row['command'])==expected_link,'Unexpected link beyond policy object/wrappers')
    require(session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[selected['object']],'Unexpected session object change')
    require(report['runtimeLayout']==historical['runtimeLayout'] and set(report['runtimePayloads'])==set(historical['runtimePayloads']),'Runtime layout changed')
    for name,row in historical['runtimePayloads'].items():require(report['runtimePayloads'][name]['originalCompiledBinding']==row['originalCompiledBinding'],'Changed existing Java payload '+name)
    compiled=artifact('gpu-stb-session-link-reference-1.51.json');final=artifact('network-setup-final-reference-v151.json')
    require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Missing final JNI/CFG proof')
    require(final['status']=='passed_actual_application_dns_resolver_routing' and final['sourceExecutable']==session['executable'] and final['newUndefinedImports']==[] and len(final['routes'])==5 and not final['systemDnsSetterImported'] and not final['dnsTransportReimplemented'] and final['priorUndefinedImportsPreserved'] and final['oldVmImageAndJavaPayloadsPreserved'] and not final['globalNetTermImported'] and not final['consoleTested'],'Wrong final setup ABI/call retention')
    for data in (compiled,final):
        for row in data['inputs']:verify(row)
    require(session['workerDeadlineSeconds']==120 and report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'],'Lost deadline/license scope')
