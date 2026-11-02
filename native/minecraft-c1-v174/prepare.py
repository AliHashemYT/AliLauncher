"""Derive new versioned harness/delivery files without mutating old outputs."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OLD=ROOT/'native/minecraft-c1-v173'

def main():
 text=(OLD/'build.py').read_text().replace('v173','v174').replace('1.73','1.74')
 text=text.replace('artifacts/minecraft-c1-build-1.72-v3.json','artifacts/minecraft-c1-build-1.73-v1.json')
 text=text.replace("replace('v172', 'v174').replace('1.72', '1.74')", "replace('v173', 'v174').replace('1.73', '1.74')")
 text=text.replace("('identity.h', 'v172', '1.72', base['buildId'])", "('identity.h', 'v173', '1.73', base['buildId'])")
 start=text.index("        if source.name == 'main.c':");end=text.index('        generated = out / source.name',start)
 text=text[:start]+'''        if source.name == 'main.c':
            needle='if(setenv("ALSOFT_DRIVERS","orbis",1)||setenv("ALSOFT_LOGLEVEL","0",1))finish(0,EIO);'
            assert text.count(needle)==1
            text=text.replace(needle,'if(setenv("ALSOFT_DRIVERS","orbis",1)||setenv("ALSOFT_LOGLEVEL","0",1)||setenv("ALSOFT_LOCAL_PATH","/app0/runtime",1))finish(0,EIO);')
'''+text[end:]
 needle="    link = [x for x in link if not x.startswith('--Map=')]"
 assert text.count(needle)==1
 text=text.replace(needle,'''    openal_report=ROOT/'artifacts/openal-cwd-build-1.74-v1.json'
    openal=json.loads(openal_report.read_text());new_audio=openal['variants']['orbis']['archive'];checked(new_audio)
    old_audio=openal['variants']['orbis']['originalArchive'];checked(old_audio)
    assert link.count(old_audio['path'])==1
    link[link.index(old_audio['path'])]=new_audio['path']
    sources+=[openal['variants']['orbis']['source']]
'''+needle)
 text=text.replace("prior172ResourceAudioAndRuntimeCodePreserved=True", "priorRuntimeAndBridgePreserved=True, audioOutArchive=new_audio, openalCwdBuild=bind(openal_report), openalOptionalDataSearchFixed=True")
 text=text.replace("normal_gameplay_worker_handoff_corrected_console_pending", "normal_gameplay_OpenAL_HRTF_cwd_abort_corrected_console_pending")
 text=text.replace('Additive correction of the 1.72 normal-mode worker handoff.', 'Additive correction of the console-confirmed OpenAL HRTF cwd abort.')
 text=text.replace('Keep all actual VM, heap, native GPU, input and audio machine code intact.', 'Keep all actual VM, heap, native GPU and input machine code intact.')
 target=HERE/'build.py';assert not target.exists();target.write_text(text)
 for name in ['package.py','package-with-runtime.py','stage.py','collect.py','evidence.py','test_evidence.py']:
  target=HERE/name;assert not target.exists()
  text=(OLD/name).read_text().replace('v173','v174').replace('1.73','1.74')
  if name=='package.py':
   text=text.replace('minecraft-c1-reference-1.74-v2.json','minecraft-c1-reference-1.74-v1.json')
   text=text.replace('Fixes confirmed1.72 ECANCELED worker sentinel before Java; preserves the bundled normal-mode changes.', 'Fixes console-confirmed uncaught OpenAL HRTF current_path/getcwd ENOSYS exception; preserves C1, GPU, input and normal-mode fixes.')
   text=text.replace('Corrects1.72 startup cancellation before Java.', 'Corrects the native OpenAL HRTF optional-directory exception confirmed by1.73 kernel backtrace.')
   needle="for name in ['minecraft-c1-1.72-outcome-v1.json'"
   assert text.count(needle)==1
   text=text.replace(needle,"for name in ['minecraft-c1-1.73-outcome-v1.json','openal-cwd-build-1.74-v1.json','openal-cwd-reference-1.74-v1.json','minecraft-c1-1.72-outcome-v1.json'")
  if name=='stage.py':text=text.replace("ancestorIndex='H:/JAVA PS4/artifacts/minecraft-c1-handoff-1.71-v1.json'", "ancestorIndex='H:/JAVA PS4/artifacts/minecraft-c1-handoff-1.73-v1.json'")
  target.write_text(text)

if __name__=='__main__':main()
