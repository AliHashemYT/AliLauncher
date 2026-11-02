"""Avoid opening the same cached ImageReader twice in the rejection fixture."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
target=HERE/'build-v2.py';assert not target.exists()
text=(HERE/'build.py').read_text().replace('java-audio-format-image-v1','java-audio-format-image-v2')
old="    missing=list(command);missing[6]=old['runtimeImage']['path'];text=run(missing,'reject-old-image',True);assert 'resource set' in text"
new="    oldcopy=out/'old-image-negative-copy';shutil.copyfile(old['runtimeImage']['path'],oldcopy);assert bind(oldcopy)['sha256']==old['runtimeImage']['sha256']\n    missing=list(command);missing[6]=oldcopy;text=run(missing,'reject-old-image',True);assert 'resource set' in text"
assert text.count(old)==1;text=text.replace(old,new);target.write_text(text)
target=HERE/'build-vm-v2.py';assert not target.exists()
target.write_text((HERE/'build-vm.py').read_text().replace('java-audio-format-image-v1','java-audio-format-image-v2'))
target=HERE.parents[1]/'native/audio-format-diagnostics-v141/build-session-v2.py';assert not target.exists()
target.write_text((target.with_name('build-session.py')).read_text().replace('java-audio-format-image-v1','java-audio-format-image-v2'))
print('Created selected image/VM/session recipes; previous failure preserved.')
