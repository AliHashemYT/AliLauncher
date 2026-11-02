"""Compile the isolated game bridge against actual target modules; run real Main."""
from datetime import datetime, timezone
from pathlib import Path
import argparse, importlib.util, json, os, subprocess, zipfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('game_inputs_v1',ROOT/'native/minecraft-launch-v1/prepare.py');prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(prepare)
binding=prepare.binding

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--inputs',type=Path,required=True);args=parser.parse_args()
    target=ROOT/'artifacts/minecraft-world-java-reference-v1.json';assert not target.exists()
    p=json.loads(args.inputs.read_text());assert p['assetsComplete'] and p['minecraftVersion']=='1.20.1'
    imagepath=ROOT/'artifacts/java-minecraft-world-image-v3.json';image=json.loads(imagepath.read_text())
    out=Path('D:/PS4-Java-Builds/minecraft-world-java-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    jdk=ROOT/'.deps/jdk-17.0.16+8';classes=out/'classes';commands=[]
    env=dict(os.environ)
    for name in ('_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH'):env.pop(name,None)
    def run(c,name,timeout=120):
        c=list(map(str,c));log=out/(name+'.log')
        with log.open('wb') as stream:
            process=subprocess.Popen(c,cwd=out,env=env,stdout=stream,stderr=subprocess.STDOUT)
            try:code=process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:process.kill();process.wait();raise
        commands.append(dict(command=c,exitCode=code,log=binding(log)));assert code==0,str(log)
        return log.read_text(errors='replace')
    source=HERE/'RealMinecraftStart.java'
    run([jdk/'bin/javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','--add-modules','java.management','-XDstringConcat=inline','-d',classes,source],'compile-against-target-base')
    jar=out/'ps4-real-minecraft-launch.jar';run([jdk/'bin/jar.exe','--create','--date','2026-07-21T00:00:00Z','--file',jar,'-C',classes,'.'],'package-bridge')
    libraries=[];natives=out/'natives';natives.mkdir()
    for row in p['desktopLibraries']:
        file=row['file'];assert binding(file['path'])==file;libraries.append(file['path'])
        if row['name'].endswith(':natives-windows'):
            with zipfile.ZipFile(file['path']) as archive:
                for name in archive.namelist():
                    if name.startswith('windows/x64/') and name.endswith('.dll'):
                        assert '..' not in Path(name).parts and '\\' not in name
                        dest=natives/Path(name).name;assert not dest.exists();dest.write_bytes(archive.read(name))
    game=out/'game';game.mkdir();(game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:5\nmaxFps:30\nfullscreen:false\n')
    logging=out/'game-log4j2.xml';logging.write_text('<Configuration status="WARN"><Appenders><Console name="Console" target="SYSTEM_OUT" follow="true"><PatternLayout pattern="[%d{HH:mm:ss}] [%t/%level]: %msg%n%throwable"/></Console></Appenders><Loggers><Root level="info"><AppenderRef ref="Console"/></Root></Loggers></Configuration>\n')
    def prop(v):return str(v).replace('\\','/').replace('\n','\\n').replace('\r','\\r')
    values=dict(mode='official-demo',version='1.20.1',client=p['client']['path'],gameDir=str(game),assetsDir=p['assetsRoot'],**{'library.count':str(len(libraries)),'deadline.seconds':'90','log4j.configuration':str(logging)})
    values.update({'library.'+str(i):v for i,v in enumerate(libraries)})
    config=out/'launch.properties';config.write_text(''.join(k+'='+prop(v)+'\n' for k,v in values.items()),encoding='utf-8')
    modules=','.join([*image['bootstrapModules'],*image['platformModules']])
    command=[jdk/'bin/java.exe','-Xms128m','-Xmx1024m','-XX:MaxMetaspaceSize=128m','--limit-modules',modules,'--add-modules',modules.removeprefix('java.base,'),
        '--patch-module','java.desktop='+str(Path(image['outputDirectory'])/'classes'),'-Dps4java.launch.mode=diagnostic','-Dorg.lwjgl.opengl.explicitInit=true','-Dio.netty.noUnsafe=true','-Dio.netty.noPreferDirect=true','-Dorg.lwjgl.system.allocator=system',
        '-Djava.library.path='+str(natives),'-Dorg.lwjgl.librarypath='+str(natives),'-Duser.dir='+str(game),'-cp',jar,'org.ps4java.launch.RealMinecraftStart',config,out/'minecraft.log']
    run(command,'actual-unchanged-client-demo',150)
    game_log=out/'minecraft.log';text=game_log.read_text(errors='replace')
    assert 'REAL_MINECRAFT real_glfw_opengl_provider_installed' in text
    assert 'REAL_MINECRAFT actual_title_screen_stable_no_loading_overlay' in text
    assert 'REAL_MINECRAFT diagnostic_normal_client_stop_requested' in text and 'Stopping!' in text
    result=dict(schema=1,status='real_official_demo_title_observed_with_isolated_signed_client_on_host',outputDirectory=str(out),
        launchPreparation=binding(args.inputs),source=binding(source),builder=binding(__file__),bridgeJar=binding(jar),targetImageBuild=binding(imagepath),
        hostConfiguration=binding(config),loggingConfiguration=binding(logging),gameLog=binding(game_log),commands=commands,
        originalClient=p['client'],clientJarModified=False,signatureValidationEnabled=True,certificateValidationBypassed=False,
        emptyTokenDemoOnly=True,multiplayerDisabled=True,titleClass='euw',loadingOverlayRequiredAbsent=True,
        titleStableObservations=3,normalStopRequested=True,hostProcessExitCode=0,actualTitleObservedOnHost=True,
        sourceDesktopClassesPatched=True,targetModulesUsedForCompilation=True,targetNativeBindingsExecuted=False,
        consoleTested=False,nativeTitleVerified=False,jitEnabledOnTarget=False,nativePlay=False)
    target.write_text(json.dumps(result,indent=2)+'\n');(out/'report.json').write_bytes(target.read_bytes());print(json.dumps(dict(report=str(target),titleObserved=True,bridge=result['bridgeJar'])))

if __name__=='__main__':main()
