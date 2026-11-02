"""Retain153's complete static gates and isolate the diagnostic-only154 delta."""
from pathlib import Path
import importlib.util,json
ROOT=Path(__file__).resolve().parents[3]
FIELDS=('phaseTraceReference','phaseTraceSource','phaseTraceObject','phaseTracePreviousSession','phaseTracePreviousCapture','phaseTracePatch','phaseTracePolicy')

def validate(report,rows,binding,require):
    def verify(row):
        path=Path(row['path']).resolve()
        if path in rows:require(rows[path]==row,'Conflicting phase observer input '+str(path))
        else:require(binding(path)==row,'Changed phase observer input '+str(path));rows[path]=row
    def read(row):verify(row);return json.loads(Path(row['path']).read_text())
    def artifact(name):return read(binding(ROOT/'artifacts'/name))
    verify(binding(__file__))
    historical=artifact('gpu-java-package-1.53.json');old=read(historical['sessionReport']);session=read(report['sessionReport']);embedded=read(report['embeddedMetadata'])
    path=ROOT/'native/gpu/window-delivery-v153/tls_gates.py';verify(binding(path));spec=importlib.util.spec_from_file_location('retained153_tls_gates',path);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior);prior.validate(historical,rows,binding,require)
    rejected=artifact('gpu-window-console-1.53-partial.json')
    require(rejected['appVersion']=='1.53' and rejected['runId']=='2093572' and rejected['buildId']==old['buildId'] and rejected['cleanExitUserConfirmed'] and not rejected['userReportedCrash'] and not rejected['fullCombinedSuccess'],'Wrong rejected153 evidence')
    require(rejected['rawSummary']['code']==60 and not rejected['rawSummary']['workerJoined'] and rejected['observedTlsComponent'] is None,'153 rejection was not a pre-TLS worker deadline')
    verify(rejected['consoleReceipt']);verify(rejected['delivery'])
    for row in rejected['rawRecords']:verify(row)
    require(session['appVersion']=='1.54' and session['phaseTracePreviousSession']==historical['sessionReport'],'Wrong observer ancestor')
    for key in FIELDS:require(report[key]==session[key]==embedded[key],'Phase metadata mismatch '+key)
    reference=read(session['phaseTraceReference']);capture=read(session['phaseTracePreviousCapture']);patch=read(session['phaseTracePatch'])
    require(reference['status']=='passed_actual_phase_sampler_edges_concurrency_and_console_trace_replay' and reference['edgeChecks']==1001229 and reference['concurrentCalls']==80000 and reference['phaseSlots']==4096 and reference['counterBytes']==32768 and reference['firstOccurrencesRetained']==4 and reference['laterPowerOfTwoSamples'] and reference['unknownAndNoncanonicalMessagesAlwaysRetained'] and reference['counterSaturationVisible'] and reference['allNonPhaseCheckpointsPreservedInOrder'] and not reference['deadlineChanged'] and not reference['vmOrJavaCodeChanged'] and not reference['consoleTested'] and not reference['elapsedTimeImprovementMeasured'],'Sampler proof or scope changed')
    require([(r['appVersion'],r['runId'],r['originalJavaStageEvents'],r['sampledJavaStageEvents']) for r in reference['replays']]==[('1.52','2098680',38099,791),('1.53','2093572',37178,758)],'Wrong real trace replays')
    for row in reference['inputs']:verify(row)
    for row in capture['files']:verify(row)
    require(capture['runs']['2093572']['code']==60 and not capture['runs']['2093572']['workerJoined'] and capture['runs']['2093572']['javaTls'] is None,'Wrong original capture')
    require(session['phaseTraceSource']==reference['source'] and session['phaseTracePolicy']==dict(canonicalPrefix='Zero VM phase ',phaseSlots=4096,firstOccurrences=4,laterPowerOfTwoSamples=True,allOtherMessagesAlwaysDurable=True,counterSaturationVisible=True),'Unexpected diagnostic policy')
    changed={'appVersion','probe','buildId','outputDirectory','identityHeader','executable','mainObject','bootstrapSource','sessionObjects','actualAudioRuntimeBuild','actualGlfwRuntimeBuild','classLoadLogPath','classLoadLogOption','commands','inputs','scope',*FIELDS}
    require(set(session)==set(old)|set(FIELDS),'Unexpected observer metadata shape')
    for key in old:
        if key not in changed:require(session[key]==old[key],'Changed non-diagnostic component '+key)
    require(session['activeJvmArchive']==old['activeJvmArchive'] and session['runtimeImage']==old['runtimeImage'] and session['workerDeadlineSeconds']==120 and session['staticBindings']==4424,'VM/image/deadline/registry changed')
    require(len(patch['sources'])==3 and len(patch['headers'])==2,'Wrong observer patch coverage')
    replacements={old['executable']['path']:session['executable']['path']}
    def compiler(previous,current):
        before=next(item['command'] for item in old['commands'] if '-c' in item['command'] and item['command'][item['command'].index('-c')+1]==previous)
        after=next(item['command'] for item in session['commands'] if '-c' in item['command'] and item['command'][item['command'].index('-c')+1]==current)
        expected=[session['outputDirectory'] if part==old['outputDirectory'] else part for part in before];expected[expected.index('-c')+1]=current;expected[expected.index('-o')+1]=after[after.index('-o')+1]
        require(expected==after,'Observer compiler policy changed');return before[before.index('-o')+1],after[after.index('-o')+1]
    for item in patch['sources']:
        verify(item['previous']);verify(item['current']);require(Path(item['previous']['path']).parent==Path(old['outputDirectory']),'Wrong source ancestor')
        before=Path(item['previous']['path']).read_text();after=Path(item['current']['path']).read_text()
        if Path(item['current']['path']).name=='main.c':
            after=after.replace('extern int ps4java_phase_trace_keep(const char*);\n','').replace('if(trace_file && ps4java_phase_trace_keep(stage)){fputs("{\\"javaStage\\":",trace_file);','if(trace_file){fputs("{\\"javaStage\\":",trace_file);')
        require(after==before.replace('1.53','1.54').replace('v153','v154').replace(old['buildId'],session['buildId']),'Change beyond sampling observer/identity')
        a,b=compiler(item['previous']['path'],item['current']['path']);replacements[a]=b
    previousmain=str(Path(old['outputDirectory'])/'main.c');a,b=compiler(previousmain,session['phaseTraceSource']['path']);require(b==session['phaseTraceObject']['path'],'Wrong observer object');verify(session['phaseTraceObject'])
    for item in patch['headers']:
        verify(item['previous']);verify(item['current']);require((item['previous']['bytes'],item['previous']['sha256'])==(item['current']['bytes'],item['current']['sha256']),'Integrity header changed')
    before=read(old['actualAudioRuntimeBuild']);actual=read(session['actualAudioRuntimeBuild']);require(actual==dict(before,strictLink=session['executable']) and session['actualGlfwRuntimeBuild']==session['actualAudioRuntimeBuild'],'Underlying runtime changed')
    expected=[replacements.get(part,part) for part in next(item['command'] for item in old['commands'] if '-pie' in item['command'])];expected.insert(expected.index(old['activeJvmArchive']['path']),session['phaseTraceObject']['path']);require(expected==next(item['command'] for item in session['commands'] if '-pie' in item['command']),'Unexpected link delta')
    require(session['sessionObjects']==[binding(replacements.get(row['path'],row['path'])) for row in old['sessionObjects']]+[session['phaseTraceObject']],'Unexpected session object delta')
    require(set(report['runtimePayloads'])==set(historical['runtimePayloads']) and len(report['runtimePayloads'])==report['runtimeLayout']['runtimeFileCount']==61,'Runtime inventory changed')
    for name,row in historical['runtimePayloads'].items():require(report['runtimePayloads'][name]['originalCompiledBinding']==row['originalCompiledBinding'],'Runtime bytes changed '+name)
    compiled=artifact('gpu-stb-session-link-reference-1.54.json');require(compiled['sourceExecutable']==session['executable'] and compiled['actualJniMappingsVerified']==4424 and compiled['actualJniPointerRelocationsVerified']==8848,'Missing actual JNI proof')
    final=artifact('phase-final-reference-v154.json');require(final['sourceExecutable']==session['executable'] and final['newUndefinedImports']==[] and final['vmAndImagePreserved'] and len(final['routes'])==10 and final['actualPhaseObserverCallVerified'] and final['actualTlsBootstrapCallVerified'] and final['actualTlsResultSerializationCallVerified'] and not final['consoleTested'],'Missing actual observer/TLS/retained routes')
    for value in (compiled,final):
        for row in value['inputs']:verify(row)
    for name,count in [('tls-receipt-reference-v154.json',158),('network-prerequisites-receipt-reference-v154.json',365),('ec-receipt-reference-v154.json',66)]:
        value=artifact(name);require(value['checks']==count and value['validator']==binding(Path(__file__).parent/'record.py') and not value['completeHardwareReceiptConstructed'],'Lost component failure cases')
        for row in value['inputs']:verify(row)
    require(report['privateFixturePackage'] and not report['publicBinaryRedistributionReady'] and not report['nativePlay'],'Lost private/native-Play scope')
