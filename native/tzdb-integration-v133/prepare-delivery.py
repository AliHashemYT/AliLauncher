"""Create isolated1.33 delivery/check helpers without changing frozen ancestors."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def edit(path,old,new,count=1):
    text=path.read_text();assert text.count(old)==count,(path,old,text.count(old));path.write_text(text.replace(old,new))
def main():
    for folder in ('window-delivery','audio','elf-fast','stb-runtime'):
        src=ROOT/('native/gpu/'+folder+'-v132');dst=ROOT/('native/gpu/'+folder+'-v133');assert not dst.exists();dst.mkdir()
        for p in src.iterdir():
            if p.is_file() and p.suffix in ('.py','.md'):(dst/p.name).write_text(p.read_text().replace('1.32','1.33').replace('v132','v133'))
    here=ROOT/'native/gpu/window-delivery-v133'
    edit(here/'freeze_inputs.py','1.31','1.32',3);edit(here/'test-freeze.py','1.31','1.32',3)
    edit(ROOT/'native/gpu/audio-v133/build.py','native/minecraft-support-v1/build-session.py','native/tzdb-integration-v133/build-session.py')
    fields="'timezoneBuild','timezoneReference','timezoneData','timezonePayloads','timezonePreflight','sourcePatch','vmOrJavaProbeChanged','timezonePropertyOverrideAdded'"
    p=here/'package.py';edit(p,"'nettyAllocationPolicy')","'nettyAllocationPolicy',"+fields+")")
    edit(p,"files.update(self.session['supportPayloads'])","files.update(self.session['supportPayloads'])\n        require(set(self.session['timezonePayloads'])=={'runtime/lib/tzdb.dat'} and not set(files)&set(self.session['timezonePayloads']),'Timezone runtime payload set')\n        files.update(self.session['timezonePayloads'])")
    edit(p,"'runtimeFileCount':46","'runtimeFileCount':47")
    edit(p,"('native/minecraft-support-v1'","('native/tzdb-v1','native/minecraft-support-tzdb-v1','native/tzdb-integration-v133','native/minecraft-support-v1'")
    anchor="        self.report['supportNoticesBuild']=support_row"
    edit(p,anchor,anchor+"\n        timezone,timezone_row=self.read_report('java-tzdb-build-v1.json')\n        require(timezone_row==self.session['timezoneBuild'] and timezone['runtimeTzdb']==self.session['timezoneData'],'Timezone source data identity')\n        for index,item in enumerate(timezone['legalFiles']):\n            self.stage_copy(item['path'],'notices/java-tzdb/'+str(index)+'-'+Path(item['path']).name,item['sha256'])\n        self.stage_copy(timezone_row['path'],'sources/provenance/java-tzdb-build-v1.json',timezone_row['sha256'])")
    edit(p,'This revision retains the working static legacy verifier and adds13 official support libraries with35 bounded assertions (76 combined), after41 original assertions.','This revision repairs missing runtime timezone data through source-generated tzdb.dat and an exact hash preflight. It retains the working static legacy verifier and all28 official libraries with76 bounded assertions unchanged.')
    p=here/'stage.py'
    edit(p,"runtime_targets.update(report['supportPayloads'])","runtime_targets.update(report['supportPayloads'])\n    require(set(report['timezonePayloads'])=={'runtime/lib/tzdb.dat'} and not runtime_targets&set(report['timezonePayloads']),'Timezone payload set/overlap')\n    runtime_targets.update(report['timezonePayloads'])")
    edit(p,'len(runtime_targets)==46','len(runtime_targets)==47');edit(p,'Exact forty-six Java runtime payloads required','Exact forty-seven Java runtime payloads required')
    p=here/'record.py'
    edit(p,"'nettyAllocationPolicy','managementImageBuild'","'nettyAllocationPolicy',"+fields+",'managementImageBuild'")
    p=here/'stb_gates.py'
    edit(p,"report['runtimeLayout']['runtimeFileCount']==46","report['runtimeLayout']['runtimeFileCount']==47")
    with p.open('a') as f:f.write('''
    timezone=read('java-tzdb-build-v1.json')
    tz_reference=read('minecraft-support-tzdb-reference-v1.json')
    require(timezone['sourceCommit']=='4393b4c31a406bdf46aea1c092c1828846a5b962' and timezone['runtimeTzdb']==session['timezoneData'] and timezone['runtimeTzdb']['sha256']==timezone['independentBuildTzdb']['sha256'],'Wrong source-built timezone data')
    require(tz_reference['status']=='passed_minecraft_support_tzdb_host_reference' and tz_reference['sourceTzdbBuild']==session['timezoneBuild'] and tz_reference['runtimeTzdb']==session['timezoneData'] and tz_reference['combinedChecks']==76 and tz_reference['heapBytes']==33554432,'Wrong timezone repair host reference')
    require(tz_reference['missingTzdb']['result']==dict(libraries=255,libraryChecks=41,support=55,supportChecks=31) and tz_reference['repairedTzdb']['result']==dict(libraries=255,libraryChecks=41,support=63,supportChecks=35),'Missing exact old-failure/new-repair host comparison')
    for key in ('''+fields+'''):
        require(report[key]==embedded[key]==session[key],'Timezone metadata differs: '+key)
    require(session['timezoneBuild']==binding(ROOT/'artifacts/java-tzdb-build-v1.json') and session['timezoneReference']==binding(ROOT/'artifacts/minecraft-support-tzdb-reference-v1.json') and session['timezonePayloads']=={'runtime/lib/tzdb.dat':session['timezoneData']} and session['timezonePreflight'] and not session['vmOrJavaProbeChanged'] and not session['timezonePropertyOverrideAdded'],'Timezone identity/policy differs')
    item=session['timezoneData'];verify(item)
    require(report['runtimePayloads']['runtime/lib/tzdb.dat']['originalCompiledBinding']==item and source.count('check_file("/app0/runtime/lib/tzdb.dat",'+str(item['bytes'])+',"'+item['sha256']+'"')==1,'Missing actual timezone preflight/runtime payload')
    require('"-Duser.timezone=' not in source,'Timezone data bypass through target property')
    verify(session['sourcePatch']);patches=json.loads(Path(session['sourcePatch']['path']).read_text())
    require(len(patches)==3 and all(p['onlyVersionIdentityAndClassLogAndTimezonePreflightChanged'] for p in patches),'App source patch scope differs')
    previous=json.loads(Path(session['baselineSession']['path']).read_text());verify(session['baselineSession'])
    for key in ('activeJvmArchive','runtimeImage','supportReference','supportSessionReference','supportSource','supportObject','supportProbeJar','supportPayloads','minecraftPayloads','minecraftSessionObject'):
        require(session[key]==previous[key],'Timezone repair changed working VM/Java/fixture bytes: '+key)
    preflight='    if(check_file("/app0/runtime/lib/tzdb.dat",'+str(item['bytes'])+',"'+item['sha256']+'",&window_bytes,window_sha))return r->code=EIO;'
    for patch in patches:
        verify(patch['previous']);verify(patch['current'])
        old_text=Path(patch['previous']['path']).read_text();current_text=Path(patch['current']['path']).read_text()
        if Path(patch['current']['path']).name=='zero_bootstrap_gpu.cpp':current_text=current_text.replace(preflight+'\\n','').replace(session['classLoadLogOption'],previous['classLoadLogOption'].replace('v132','v133'))
        require(current_text.replace('1.33','1.32').replace('v133','v132')==old_text,'Source changed beyond timezone preflight/version/classlog')
    for index,legal in enumerate(timezone['legalFiles']):
        verify(legal);relative='notices/java-tzdb/'+str(index)+'-'+Path(legal['path']).name
        require(payload_manifest['payloadFilesBeforeManifest'][relative]['sha256']==legal['sha256'],'Missing exact timezone source notice')
''')
    # The actual inference engine stays linked, but inspect the new final ELF.
    src=ROOT/'native/minecraft-support-v1/test-verifier-link.py';dst=ROOT/'native/tzdb-integration-v133/test-verifier-link.py';assert not dst.exists();dst.write_text(src.read_text().replace('1.32','1.33'))
    text='''# GPU1.33: source-built timezone runtime data

GPU1.32 is a partial run:41 old assertions and31 new assertions pass, then
CommonsCompress ZIP sees NoClassDefFoundError from an earlier failed
ZoneInfoFile initialization. Both raw runs and the formal rejection remain.
The exact55/31 failure is reproduced on host by omitting lib/tzdb.dat; adding
source-generated data alone restores63/35 and the combined76 assertions.

This candidate adds the pinned-source tzdb database at runtime/lib/tzdb.dat
with an exact byte/SHA256 preflight. Java probes, official JARs, four-module
image,510-member VM,4347 JNI and graphics/input/audio paths are unchanged.
No timezone property workaround is added. Two independent source builds,
actual Java consumers and missing/repaired same-options tests are required.
All previous packaging/import/ELF/collector gates remain required.

PC repair does not establish PS4 success. User installs and runs manually;
no remote control or repeated physical keyboard/mouse exercise. Native Play
stays locked. JIT, gameplay, network/auth, Fabric and performance remain open.
Private fixture notice and historical source-reproducibility limits remain.
'''
    (here/'README.md').write_text(text);doc=ROOT/'docs/native-gpu-stb-1.33.md';assert not doc.exists();doc.write_text(text)
    print('Created isolated1.33 timezone delivery/check helpers.')
if __name__=='__main__':main()
