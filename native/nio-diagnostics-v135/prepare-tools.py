"""Create isolated1.35 delivery tools; do not mutate any completed revision."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        src=ROOT/('native/gpu/'+name+'-v134');dst=ROOT/('native/gpu/'+name+'-v135');assert not dst.exists();dst.mkdir()
        for path in src.iterdir():
            if path.is_file():
                target=dst/path.name
                if path.suffix in ('.py','.md'):target.write_text(path.read_text().replace('1.34','1.35').replace('v134','v135'))
                else:shutil.copyfile(path,target)
    def edit(path,old,new,count=1):
        text=path.read_text();assert text.count(old)==count,(str(path),old,text.count(old));path.write_text(text.replace(old,new))
    folder=ROOT/'native/gpu/window-delivery-v135'
    for name in ('stb_gates.py','record.py'):
        edit(folder/name,'-Xlog:class+load=info:file=','-Xlog:class+load=info,class+init=info,exceptions=info:file=')
    edit(folder/'stb_gates.py','native/nio-probe-v1/delivery-gate.py','native/nio-diagnostics-v135/delivery-gate.py')
    edit(folder/'package.py',"('native/nio-fs-v1'","('native/nio-diagnostics-v135','native/nio-provider-reference-v1','native/nio-link-checks-v135','native/nio-fs-v1'")
    edit(ROOT/'native/gpu/audio-v135/build.py','native/nio-probe-v1/build-session.py','native/nio-diagnostics-v135/build-session.py')
    edit(folder/'freeze_inputs.py','1.33','1.34',3)
    edit(folder/'test-freeze.py','1.33','1.34',3)
    src=ROOT/'native/nio-probe-v1/delivery-gate.py';text=src.read_text().replace('1.34','1.35').replace('v134','v135')
    text=text.replace(r'if\(!r->code\)',r'if\(!r->code \|\| r->code==EPROTO\)')
    anchor="    require(source.count('ps4java_gpu_java_nio_filesystem(env,\"/app0/runtime\",nio_output,stage)')==1"
    assert text.count(anchor)==1
    text=text.replace(anchor,"    require(source.count('const int earlier_code=r->code;')==1 and source.count('if(earlier_code)r->code=earlier_code;')==1,'Earlier failure must survive independent NIO observation')\n"+anchor)
    (HERE/'delivery-gate.py').write_text(text)
    link=ROOT/'native/nio-link-checks-v135';link.mkdir()
    (link/'test-verifier-link.py').write_text((ROOT/'native/nio-link-checks-v1/test-verifier-link.py').read_text().replace('1.34','1.35').replace('v134','v135'))
    print('Created isolated1.35 tools; no package/upload/result claim.')
if __name__=='__main__':main()
