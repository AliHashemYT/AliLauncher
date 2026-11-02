"""Real demo startup on host interpreter/one CPU/SerialGC at game VM limits.

Windows interpreter timing is not a PS4 Zero or game performance measurement.
"""
from datetime import datetime,timezone
from pathlib import Path
import importlib.util,json,os,subprocess,time
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('mc_int_binding',ROOT/'native/minecraft-launch-v1/prepare.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);binding=m.binding
def main():
    target=ROOT/'artifacts/minecraft-interpreter-startup-host-v1.json';assert not target.exists()
    referencepath=ROOT/'artifacts/minecraft-real-launch-reference-v4.json';reference=json.loads(referencepath.read_text())
    out=Path('D:/PS4-Java-Builds/minecraft-interpreter-startup-host-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    game=out/'game';game.mkdir();(game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:4\nmaxFps:30\nfullscreen:false\n')
    config=out/'launch.properties';text=Path(reference['hostConfiguration']['path']).read_text();previous=str(Path(reference['outputDirectory'])/'game').replace('\\','/')
    text=text.replace('gameDir='+previous,'gameDir='+str(game).replace('\\','/')).replace('deadline.seconds=90','deadline.seconds=540');config.write_text(text)
    command=list(reference['commands'][-1]['command']);at=command.index('-cp');command[at:at]=['-Xint','-XX:ActiveProcessorCount=1','-XX:+UseSerialGC','-XX:MaxRAM=2048m','-XX:CompressedClassSpaceSize=16m','-Xss8m']
    command=[('-Duser.dir='+str(game)) if arg.startswith('-Duser.dir=') else arg for arg in command];command[-2]=str(config);command[-1]=str(out/'minecraft.log')
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    start=time.monotonic();timeout=False
    with (out/'process.log').open('wb') as f:
        p=subprocess.Popen(command,cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT)
        try:code=p.wait(timeout=600)
        except subprocess.TimeoutExpired:timeout=True;p.kill();code=p.wait()
    log=out/'minecraft.log';text=log.read_text(errors='replace') if log.exists() else ''
    title='REAL_MINECRAFT actual_title_screen_stable_no_loading_overlay' in text
    result=dict(schema=1,status='actual_title_observed_on_host_interpreter' if title and code==0 else 'host_interpreter_startup_blocked',
        outputDirectory=str(out),source=binding(__file__),previousHostReference=binding(referencepath),bridge=reference['bridgeJar'],
        configuration=binding(config),log=binding(log) if log.exists() else None,command=command,exitCode=code,timedOut=timeout,
        elapsedHostSeconds=time.monotonic()-start,actualTitleObserved=title,hostInterpreterOnly=True,activeProcessors=1,serialGc=True,
        heapMiB=1024,maxMetaspaceMiB=128,classSpaceMiB=16,zeroVmExecuted=False,consoleTested=False,gamePerformanceMeasured=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),status=result['status'],elapsedHostSeconds=result['elapsedHostSeconds'])),flush=True)
if __name__=='__main__':main()
