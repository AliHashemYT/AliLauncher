"""Bounded actual Minecraft demo startup; distinguish host from target evidence."""
from datetime import datetime, timezone
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, subprocess, zipfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location('launch_prepare_v1', ROOT/'native/minecraft-launch-v1/prepare.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
binding = prepare.binding

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--mode', choices=['adapted', 'desktop'], required=True)
    parser.add_argument('--heap-mib', type=int, default=1024)
    parser.add_argument('--timeout', type=int, default=180)
    args = parser.parse_args()
    if not 128 <= args.heap_mib <= 2048 or not 10 <= args.timeout <= 600:
        raise ValueError('Host reference bounds')
    prepared = json.loads(args.inputs.read_text())
    out = Path('D:/PS4-Java-Builds/minecraft-real-startup-host-v3') / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    jdk = ROOT/'.deps/jdk-17.0.16+8'
    classes = out/'classes'
    compile = [str(jdk/'bin/javac.exe'), '-encoding', 'UTF-8', '-d', str(classes), str(HERE/'RealMinecraftStart.java')]
    subprocess.run(compile, check=True, capture_output=True)
    native_dir = out/'natives'
    native_dir.mkdir()
    libraries = []
    if args.mode == 'adapted':
        rows = [row['actual'] for row in prepared['libraries']]
    else:
        rows = [row['file'] for row in prepared['desktopLibraries']]
    for row in rows:
        if binding(row['path']) != row:
            raise ValueError('Prepared library changed')
        libraries.append(row['path'])
        if args.mode == 'desktop' and 'natives-windows' in Path(row['path']).name:
            with zipfile.ZipFile(row['path']) as archive:
                for entry in archive.infolist():
                    if entry.filename.lower().endswith('.dll'):
                        if not entry.filename.startswith('windows/x64/'):
                            continue
                        if '..' in Path(entry.filename).parts or '\\' in entry.filename:
                            raise ValueError('Unexpected nested native entry')
                        target = native_dir/Path(entry.filename).name
                        if target.exists():
                            raise ValueError('Native filename collision')
                        target.write_bytes(archive.read(entry))
    client = prepared['client']
    if binding(client['path']) != client:
        raise ValueError('Client changed')
    modules = 'java.base,java.logging,java.management,java.xml,java.desktop,jdk.unsupported,jdk.zipfs,jdk.crypto.ec'
    options = ['-Xms128m', '-Xmx'+str(args.heap_mib)+'m', '--limit-modules', modules,
               '--add-modules', modules.removeprefix('java.base,'),
               '-Djava.awt.headless=true', '-Dio.netty.noUnsafe=true', '-Dio.netty.noPreferDirect=true',
               '-Dorg.lwjgl.system.allocator=system', '-Dorg.lwjgl.util.NoChecks=false',
               '-Djava.library.path='+str(native_dir), '-Dorg.lwjgl.librarypath='+str(native_dir),
               '-Dminecraft.launcher.brand=PS4Java-host-reference',
               '-Dminecraft.launcher.version=bringup-v1',
               '-Xlog:class+load=info:file=classes.log::filecount=0',
               '-Xlog:gc+heap=debug:file=gc.log::filecount=0']
    game = out/'game'
    game.mkdir()
    (game/'options.txt').write_text('onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:4\nmaxFps:30\nfullscreen:false\n')
    arguments = prepare.demo_arguments(str(game), prepared['assetsRoot'])
    command = [str(jdk/'bin/java.exe'), *options, '-cp', os.pathsep.join([str(classes), client['path'], *libraries]),
               'org.ps4java.launch.RealMinecraftStart', *arguments]
    env = dict(os.environ)
    for name in ('_JAVA_OPTIONS', 'JAVA_TOOL_OPTIONS', 'JDK_JAVA_OPTIONS', 'CLASSPATH'):
        env.pop(name, None)
    timed_out = False
    log = out/'startup.log'
    with log.open('wb') as stream:
        process = subprocess.Popen(command, cwd=game, env=env, stdout=stream, stderr=subprocess.STDOUT)
        try:
            code = process.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            code = process.wait()
    text = log.read_text(errors='replace')
    title = 'REAL_MINECRAFT actual_title_screen_stable_no_loading_overlay' in text
    result = dict(schema=1, status='actual_title_observed_on_host' if title else 'actual_startup_host_blocked',
        outputDirectory=str(out), mode=args.mode, preparation=binding(args.inputs),
        bootstrapSource=binding(HERE/'RealMinecraftStart.java'), runner=binding(__file__),
        command=command, exitCode=code, timedOut=timed_out, heapMiB=args.heap_mib,
        log=binding(log), actualMainInvoked='official_main_invoked_demo_no_credentials' in text,
        actualTitleClassObserved=title, normalClientStopRequested='normal_client_stop_requested' in text,
        clientJarModified=False, demoMode=True, credentialsUsed=False, hostJdk=True,
        targetRuntimeExecuted=False, consoleTested=False, nativeTitleVerified=False)
    report = out/'report.json'
    report.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(report=str(report),log=str(log),mode=args.mode,exitCode=code,
                         timedOut=timed_out,actualTitleClassObserved=title)))

if __name__ == '__main__':
    main()
