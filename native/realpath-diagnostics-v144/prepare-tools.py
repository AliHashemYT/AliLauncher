"""Create isolated1.44 delivery tools and preserve all held1.43 evidence."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def edit(path,a,b,count=1):
    text=path.read_text();assert text.count(a)==count,(path,a,text.count(a));path.write_text(text.replace(a,b))
def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        old=ROOT/('native/gpu/'+name+'-v143');new=ROOT/('native/gpu/'+name+'-v144');assert not new.exists();new.mkdir()
        for source in old.iterdir():
            if not source.is_file() or source.suffix not in ('.py','.md'):continue
            if source.name.startswith(('stage-','stb_gates_','recover-')) and source.name!='stage-mutation-v1.py':continue
            (new/source.name).write_text(source.read_text().replace('1.43','1.44').replace('v143','v144').replace('4423','4424').replace('8846','8848'))
    folder=ROOT/'native/gpu/window-delivery-v144';(folder/'stage-mutation-v1.py').rename(folder/'stage-realpath-v1.py')
    for path in (folder/'package.py',folder/'record.py'):
        edit(path,"'mutationPreviousSession','mutationPatch'","'mutationPreviousSession','mutationPatch','realpathRuntimeBuild','realpathPreviousSession','realpathPatch'")
    package=folder/'package.py';edit(package,"('native/nio-mutation-v2'","('native/nio-realpath-v1','native/realpath-diagnostics-v144','native/nio-mutation-v2'")
    edit(package,"actual['baselineBindingsPreserved']==4417","actual['baselineBindingsPreserved']==4423")
    edit(ROOT/'native/gpu/audio-v144/build.py','native/mutation-diagnostics-v144/build-session.py','native/realpath-diagnostics-v144/build-session.py')
    edit(folder/'stage-realpath-v1.py','stb_gates_mutation_v1.py','stb_gates_realpath_v1.py')
    edit(ROOT/'native/gpu/stb-runtime-v144/test-session-link-v3.py',"runtime['baselineBindingsPreserved'] == 4417","runtime['baselineBindingsPreserved'] == 4423")
    linked=ROOT/'native/realpath-link-checks-v144';linked.mkdir()
    (linked/'test-verifier-link.py').write_text((ROOT/'native/mutation-link-checks-v143/test-verifier-link-v2.py').read_text().replace('1.43','1.44').replace('v143','v144').replace('4423','4424'))
    (folder/'README.md').write_text('''# GPU1.44 checked canonicalization candidate

Selected build native/realpath-diagnostics-v144/build-session.py; package.py,
stage-realpath-v1.py, stb_gates_realpath_v1.py, record.py and schema-reference.py.
Keep all1.43 VM/image, fixtures and6 mutation adapters; add one realpath0 JNI
with checked absolute components and explicit unsupported symbolic links.
4424 JNI entries,57 runtime payloads. Historical1.43 PC package is validated
using its unchanged source gate; its held status is not a hardware success.
No remote control, typing/mouse exercise, game/JIT/performance claim.
''')
    print('Created isolated1.44 tools; realpath delta gate still required.')
if __name__=='__main__':main()
