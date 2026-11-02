"""Test the actual C formatter with failure data; no hardware-positive result."""
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]


def binding(path):
    path=Path(path).resolve()
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return {'path':str(path),'bytes':path.stat().st_size,'sha256':sha}


def main():
    inputs={};commands=[]
    def bind(path):row=binding(path);inputs[row['path']]=row;return row
    source=ROOT/'native/gpu/window/window.c';bind(source);bind(__file__)
    text=source.read_text();anchor='void ps4java_gpu_window_json(FILE* out,const Ps4JavaGpuWindowReport* r)'
    if text.count(anchor)!=1:raise ValueError('Changed actual formatter anchor')
    body=text[text.index(anchor):]
    out=Path('D:/PS4-Java-Builds/gpu-window-format-reference')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    generated=out/'format-reference.c';generated.write_text('#include "window.h"\n'+body+'''
int main(void){Ps4JavaGpuWindowReport r={0};r.attempted=1;r.code=37;r.stage=5;r.frames_drawn=2;r.frames_presented=1;
r.video.handle=9;r.video.registration_failures=1;r.video.format=(int)0x80002200;r.video.last_submitted=2;r.video.last_acknowledged=1;r.video.last_pending=1;r.pixels[3][2][1]=135;
fputs("{\\\"base\\\":0",stdout);ps4java_gpu_window_json(stdout,&r);fputs("}\\n",stdout);return 0;}
''');bind(generated)
    llvm=ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin';exe=out/'format-reference.exe';env=dict(os.environ);env['PATH']=str(llvm)+os.pathsep+env.get('PATH','')
    compile=[str(llvm/'clang.exe'),'-std=gnu11','-Wall','-Wextra','-Werror','-H','-I',str(ROOT/'native/gpu/window'),str(generated),'-o',str(exe)]
    for name,cmd in [('compile-format',compile),('run-format',[str(exe)])]:
        bind(cmd[0]);p=subprocess.run(cmd,env=env,capture_output=True,text=True,errors='replace',timeout=60);log=out/(name+'.log');log.write_text(p.stdout+p.stderr)
        commands.append({'command':cmd,'exitCode':p.returncode,'log':bind(log)})
        if p.returncode:raise ValueError('Formatter reference failed: '+str(log))
        if name.startswith('compile'):
            for line in p.stderr.splitlines():
                found=re.fullmatch(r'\.+ (.+)',line)
                if found:bind(found.group(1))
        else:data=json.loads(p.stdout)['window']
    reader=ROOT/'native/gpu/window-delivery/record.py';bind(reader);spec=importlib.util.spec_from_file_location('window_format_reader',reader);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    r.window(data)
    assert data['attempted'] is True and data['code']==37 and data['stage']==5 and data['framesDrawn']==2 and data['framesPresented']==1
    assert data['videoHandle']==9 and data['videoRegistrationFailures']==1 and data['videoFormat']==-2147474944
    assert data['lastSubmitted']==2 and data['lastAcknowledged']==1 and data['lastPending']==1 and data['pixels'][3][2][1]==135
    assert r.window_verified(data) is False
    for row in inputs.values():assert binding(row['path'])==row
    report={'schema':1,'status':'passed_actual_window_failure_formatter_reference','inputs':list(inputs.values()),'commands':commands,
            'executable':binding(exe),'formatterSource':binding(source),'reader':binding(reader),'actualFailureRecord':data,
            'consoleTested':False,'hardwarePositiveAccepted':False,'scope':'Actual C formatter copied unchanged from bound production source; failure fields/pixel geometry retain exact types and values and cannot prove window presentation.'}
    target=ROOT/'artifacts/gpu-window-format-reference-1.11.json';target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'report':str(target)}))


if __name__=='__main__':main()
