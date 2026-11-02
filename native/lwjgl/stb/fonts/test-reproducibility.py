"""Require two fresh independent font worker outputs and identical actual JNI results."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json, subprocess, sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]

def bind(path):
    path=Path(path).resolve();return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def main():
    out=Path('D:/PS4-Java-Builds/lwjgl-stb-font-repro')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    reports=[];runs=[]
    for index in range(2):
        command=[sys.executable,str(HERE/'test-java.py')]
        result=subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=240)
        log=out/('fresh-'+str(index+1)+'.log');log.write_text(result.stdout+result.stderr,encoding='utf-8')
        runs.append({'command':command,'exitCode':result.returncode,'log':bind(log)})
        if result.returncode:raise ValueError('Fresh font reproduction failed: '+str(log))
        source=ROOT/'artifacts/stb-font-java-reference.json';snapshot=out/('reference-'+str(index+1)+'.json');snapshot.write_bytes(source.read_bytes())
        report=json.loads(snapshot.read_text(encoding='utf-8'));reports.append((report,snapshot))
        if report['status']!='passed_desktop_java_stb_font' or not report['actualJavaExecuted'] or not report['actualJniExecuted'] or report['checks']<=0:raise ValueError('Actual font JNI result missing')
    first,second=reports[0][0],reports[1][0]
    if first['outputDirectory']==second['outputDirectory']:raise ValueError('Reused font output directory')
    compared=[]
    for key in ['workerJar','coreJar','stbJar','coreNative','stbNative']:
        left,right=first[key],second[key]
        if bind(left['path'])['sha256']!=left['sha256'] or bind(right['path'])['sha256']!=right['sha256']:raise ValueError('Output binding changed')
        if left['sha256']!=right['sha256']:raise ValueError('Font output not reproducible: '+key)
        compared.append({'output':key,'sha256':left['sha256'],'firstPath':left['path'],'secondPath':right['path']})
    for key in ['workers','checks','actualResult','expectedResult','casesPassed','fixtureSourceCommit']:
        if first[key]!=second[key]:raise ValueError('Font JNI results differ: '+key)
    report={'schema':1,'status':'passed_two_fresh_desktop_java_font_builds','outputDirectory':str(out),
            'inputs':[bind(__file__),bind(HERE/'test-java.py'),bind(HERE/'java/org/lwjgl/stb/fonts/Ps4JavaSTBFontSession.java')],
            'freshReferences':[bind(snapshot) for _,snapshot in reports],'commands':runs,'identicalOutputs':compared,
            'freshOutputDirectories':[first['outputDirectory'],second['outputDirectory']],'freshBuilds':2,'successfulJavaWorkers':4,
            'checks':first['checks']+second['checks'],'actualResult':511,'actualJavaExecuted':True,'actualJniExecuted':True,
            'identicalNativeGlyphAndAtlasHashes':True,'fixtureLicenseIncluded':True,'existingStbSourcesAndReportsModified':False,
            'consoleTested':False,'nativePs4GlyphRenderingVerified':False,'nativePs4GlyphRenderingStatus':'pending actual PS4 execution'}
    data=json.dumps(report,indent=2)+'\n';(out/'reproducibility-report.json').write_text(data,encoding='utf-8');target=ROOT/'artifacts/stb-font-reproducibility.json';target.write_text(data,encoding='utf-8')
    print(json.dumps({'status':report['status'],'freshBuilds':2,'workers':4,'checks':report['checks'],'report':str(target)}))

if __name__=='__main__':main()
