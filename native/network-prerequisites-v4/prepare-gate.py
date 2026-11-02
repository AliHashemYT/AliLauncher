"""Retain the150 gate and verify the exact151 policy object and link wrappers."""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[2]
def once(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
old=ROOT/'native/gpu/window-delivery-v150/network_gates.py'
text=old.read_text().replace('1.50','1.51').replace('v150','v151').replace('1.49','1.50').replace('v149','v150')
text=text.replace('network-prerequisites-reference-v3','network-prerequisites-reference-v4')
a="rejected['userReportedCrash'] and not rejected['fullCombinedSuccess'] and rejected['lastTraceRecord']=={'javaStage':'Native SceNet initialization begin'}"
b="rejected['cleanExitUserConfirmed'] and not rejected['userReportedCrash'] and not rejected['fullCombinedSuccess'] and rejected['rawSummary']['networkPrerequisites']['dns']['exceptionType']=='java.net.UnknownHostException' and rejected['rawSummary']['networkPrerequisites']['nativePrng']['result']==12"
text=once(text,a,b)
start=text.index("    require(session['networkPrerequisiteSource']==ref['sessionSource'] and delta['current']")
end=text.index("    for row in ref['inputs']",start)
text=text[:start]+'''    require(session['networkPrerequisiteSource']==ref['sessionSource'] and delta['current']==ref['sessionSource'] and delta['previous']==old['networkPrerequisiteSource'] and delta['nativeSetup']==ref['nativeNetworkSource'],'Wrong policy component source delta')
    require(delta['nativeNetSetupUnchanged'] and ref['nativeNetworkSource']['sha256']==binding(ROOT/'native/network-prerequisites-v3/native_net.hpp')['sha256'] and delta['newFirmwareApis']==[] and not delta['globalNetTermCalled'] and not delta['consoleSystemDnsChanged'] and delta['selectedDnsServers']==['192.168.1.1'] and not delta['upstreamResolverChanged'] and not delta['javaFixtureChanged'],'Unexpected process-DNS edit policy')
    require(ref['selectedDnsServers']==['192.168.1.1'] and ref['hostTargetDnsCallsInjected'] and not ref['hostRealDnsUsesTargetPolicy'] and not ref['consoleSystemDnsChanged'],'Lost host/console DNS separation')
    policy=read(ref['dnsPolicyReference']);router=read(ref['routerObservation'])
    require(policy['status']=='passed_compiled_application_dns_policy_control_flow' and policy['caseCount']==24 and policy['strictIpv4AndCanaries'] and policy['invalidExplicitPolicyFailsClosed'] and policy['singleConfigurationEnforced'] and policy['gaiReturnAndErrnoPreserved'] and not policy['systemSettingsWritten'] and not policy['dnsTransportReimplemented'] and not policy['consoleTested'],'Missing production policy failure cases')
    require(router['selectedServer']=='192.168.1.1' and router['allPositive'] and not router['systemDnsChanged'] and not router['consoleTested'] and not router['credentialsUsed'],'Missing actual PC router observations')
    for item in router['queries']:require(item['positive'] and item['server']=='192.168.1.1','Router query mismatch');verify(item['rawResponse'])
    for item in policy['inputs']:verify(item)
    require(delta['dnsPolicySource']==ref['dnsPolicySource']==policy['source'] and delta['dnsPolicyHeader']==ref['dnsPolicyHeader']==policy['header'],'Policy source binding mismatch')
''' + text[end:]
text=once(text,"grammar['checks']==273","grammar['checks']==365")
text=once(text,"    replacements={old['networkPrerequisiteObject']['path']:session['networkPrerequisiteObject']['path']}","    selected=patch['applicationDns'];verify(selected['source']);verify(selected['header']);verify(selected['object'])\n    require(selected['source']==ref['dnsPolicySource'] and selected['header']==ref['dnsPolicyHeader'] and selected['selectedServers']==['192.168.1.1'] and selected['wrapOptions']==delta['wrapOptions']==['-Wl,--wrap=sceNetGetDnsInfo','-Wl,--wrap=getaddrinfo'],'Wrong compiled process policy/link options')\n    replacements={old['networkPrerequisiteObject']['path']:session['networkPrerequisiteObject']['path']}")
a="    require(next(row['command'] for row in session['commands'] if '-pie' in row['command'])==[replacements.get(part,part) for part in next(row['command'] for row in old['commands'] if '-pie' in row['command'])],'Changed link beyond the four replacement objects')"
b="    before_policy,after_policy=normalized_compile(old['bootstrapSource']['path'],selected['source']['path']);require(after_policy==selected['object']['path'],'Wrong policy object compilation')\n    expected_link=[replacements.get(part,part) for part in next(row['command'] for row in old['commands'] if '-pie' in row['command'])]\n    expected_link.insert(expected_link.index(session['networkPrerequisiteObject']['path'])+1,selected['object']['path']);expected_link+=selected['wrapOptions']\n    require(next(row['command'] for row in session['commands'] if '-pie' in row['command'])==expected_link,'Unexpected link beyond policy object/wrappers')"
text=once(text,a,b)
text=once(text,"session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]","session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[selected['object']]")
a="final['status']=='passed_actual_scenet_module_setup_call_retention' and final['sourceExecutable']==session['executable'] and final['newUndefinedImports']==[] and final['retainedSetupCallCounts']['sceSysmoduleLoadModuleInternal']>=1"
b="final['status']=='passed_actual_application_dns_resolver_routing' and final['sourceExecutable']==session['executable'] and final['newUndefinedImports']==[] and len(final['routes'])==5 and not final['systemDnsSetterImported'] and not final['dnsTransportReimplemented']"
text=once(text,a,b)
target=ROOT/'native/gpu/window-delivery-v151/network_gates.py';assert not target.exists();ast.parse(text);target.write_text(text)
print('Prepared151 gate preserving150 verification plus policy/routing checks.')
