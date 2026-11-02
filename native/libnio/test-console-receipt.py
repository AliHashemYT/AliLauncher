"""Reject malformed evidence using the actual 1.30 run as the positive fixture."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('recorder',Path(__file__).with_name('record-console.py'))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
def main():
    receipt_path=ROOT/'artifacts/console-launch-1.30-success.json';receipt=r.read(receipt_path)
    files={Path(row['path']).name:Path(row['path']) for row in receipt['consoleFiles']}
    cap=r.read(files['capabilities.json']);log=files['diagnostic.log'].read_text()
    runner=r.read(receipt['runnerBuild']['path']);build=r.read(receipt['buildEvidence']['path'])
    if r.validate(cap,log,runner,build)!=receipt['runId']:raise ValueError('Actual positive run rejected')
    changes=[('firmware',lambda c:c.update(firmwareTarget='12.00')),
        ('play',lambda c:c.update(nativePlay=True)),('wrong_version',lambda c:c.update(appVersion='1.29')),
        ('partial_mask',lambda c:c['probes']['nioJavaMetadata'].update(result=62)),
        ('boolean_as_integer',lambda c:c['probes']['nioJavaMetadata'].update(result=True)),
        ('unreturned_method',lambda c:c['probes']['nioJavaMetadata'].update(returned=False)),
        ('unclean_local_frame',lambda c:c['probes']['nioJavaMetadata'].update(localFramePopped=False)),
        ('class_digest',lambda c:c['probes']['nioJavaMetadata'].update(classSha256='0'*64)),
        ('class_length',lambda c:c['probes']['nioJavaMetadata'].update(classBytes=3672)),
        ('false_jar_claim',lambda c:c['probes']['nioJavaMetadata'].update(javaJarClasspathVerified=True)),
        ('wrong_image',lambda c:c['probes']['jvmZeroBootstrap'].update(imageSha256='0'*64)),
        ('destroy_failure',lambda c:c['probes']['jvmZeroBootstrap'].update(destroyCode=1)),
        ('incomplete_gc',lambda c:c['probes']['jvmZeroBootstrap'].update(gcResult=3)),
        ('boolean_native_code',lambda c:c['probes']['nioNativeMetadata'].update(code=False)),
        ('same_native_identity',lambda c:c['probes']['nioNativeMetadata']['second'].update(
            device=c['probes']['nioNativeMetadata']['first']['device'],inode=c['probes']['nioNativeMetadata']['first']['inode'])),
        ('wrong_run',lambda c:c.update(runId='1-2-3'))]
    rejected=[]
    for name,change in changes:
        broken=deepcopy(cap);change(broken)
        try:r.validate(broken,log,runner,build)
        except (ValueError,KeyError,TypeError):rejected.append(name)
        else:raise ValueError('Malformed console proof accepted: '+name)
    marker='stage=NIO Java file identities returned\n'
    for name,broken in [('missing_trace',log.replace(marker,'')),('duplicate_trace',log+marker),
        ('reordered_trace',log.replace(marker,'')+marker)]:
        try:r.validate(cap,broken,runner,build)
        except (ValueError,KeyError,TypeError):rejected.append(name)
        else:raise ValueError('Malformed log accepted: '+name)
    inputs=[r.binding(path) for path in (Path(__file__),Path(r.__file__),receipt_path,*files.values(),
        receipt['runnerBuild']['path'],receipt['buildEvidence']['path'])]
    report={'schema':1,'status':'passed_console_receipt_rejections','actualPositiveRunId':receipt['runId'],
        'inputs':inputs,'positiveCases':1,'rejections':rejected,'rejectionCount':len(rejected),'newConsoleExecution':False}
    target=ROOT/'artifacts/libnio-console-receipt-reference.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'rejections':len(rejected),'report':str(target)}))
if __name__=='__main__':main()
