"""Create isolated1.43 tools; all completed1.42 recipes stay unchanged."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def edit(path,before,after,count=1):
    text=path.read_text();assert text.count(before)==count,(str(path),before,text.count(before));path.write_text(text.replace(before,after))
def main():
    for name in ('window-delivery','audio','elf-fast','stb-runtime'):
        old=ROOT/('native/gpu/'+name+'-v142');new=ROOT/('native/gpu/'+name+'-v143');assert not new.exists();new.mkdir()
        for source in old.iterdir():
            if not source.is_file() or source.suffix not in ('.py','.md'):continue
            if source.name.startswith(('stage-','stb_gates_','recover-')) and source.name!='stage-zipfs-v1.py':continue
            text=source.read_text().replace('1.42','1.43').replace('v142','v143').replace('4417','4423').replace('8834','8846')
            (new/source.name).write_text(text)
    folder=ROOT/'native/gpu/window-delivery-v143'
    (folder/'stage-zipfs-v1.py').rename(folder/'stage-mutation-v1.py')
    for path in (folder/'package.py',folder/'record.py'):
        edit(path,"'zipfsPreviousSession','zipfsPatch'","'zipfsPreviousSession','zipfsPatch','mutationRuntimeBuild','mutationPreviousSession','mutationPatch'")
    package=folder/'package.py'
    edit(package,"('native/zipfs-source-v1'","('native/nio-mutation-v2','native/mutation-diagnostics-v143','native/zipfs-source-v1'")
    edit(package,"actual['baselineBindingsPreserved']==4415","actual['baselineBindingsPreserved']==4417")
    edit(ROOT/'native/gpu/audio-v143/build.py','native/zipfs-diagnostics-v143/build-session.py','native/mutation-diagnostics-v143/build-session.py')
    stage=folder/'stage-mutation-v1.py';edit(stage,'stb_gates_zipfs_v1.py','stb_gates_mutation_v1.py')
    linked=ROOT/'native/gpu/stb-runtime-v143/test-session-link-v3.py'
    edit(linked,"runtime['baselineBindingsPreserved'] == 4415","runtime['baselineBindingsPreserved'] == 4417")
    checks=ROOT/'native/mutation-link-checks-v143';checks.mkdir()
    (checks/'test-verifier-link.py').write_text((ROOT/'native/zipfs-link-checks-v142/test-verifier-link.py').read_text().replace('1.42','1.43').replace('v142','v143'))
    (folder/'README.md').write_text('''# GPU1.43 native filesystem repair

Selected session: native/mutation-diagnostics-v143/build-session.py.
Selected package.py, stage-mutation-v1.py, stb_gates_mutation_v1.py,
record.py, schema-reference.py and freeze_inputs.py. New gate validates the
unchanged historical1.42 package with its original gate, then the exact1.43
native/registry/identity delta. No successful1.42 console result is assumed.

Keeps all1.42 Java fixtures, VM and image. Adds6 actual native filesystem
methods,4423 JNI entries total,57 runtime payloads. Checked firmware lstat
resolution avoids changing existing libc/graphics compatibility definitions.
No physical input exercise, remote control, gameplay/JIT/performance claim.
''')
    print('Created isolated1.43 tools; exact mutation gate still required.')
if __name__=='__main__':main()
