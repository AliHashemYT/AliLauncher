"""Retain the conservative CP-only rejection and add actual instruction evidence."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
target=HERE/'build-v2.py';assert not target.exists()
source=(HERE/'build.py').read_text()
source=source.replace('java-audio-format-subset-v1','java-audio-format-subset-v2')
old="""        assert not refs-available,sorted(refs-available)
        assert all(m['owner']!='javax/sound/sampled/AudioSystem' for m in methods)
        closure.append(dict(className=name,references=sorted(refs)))"""
new="""        # javac retains an unused Class constant for the inlined -1 constant.
        # A CP-only inventory is deliberately conservative; separately inspect
        # the actual emitted instructions before exempting that exact entry.
        unknown=refs-available
        assert unknown <= {'javax/sound/sampled/AudioSystem'},sorted(unknown)
        disassembly=run([JDK/'bin/javap.exe','-p','-c','-s',classes/relative],
            'actual-instructions-'+Path(relative).stem.replace('$','-'))
        assert 'javax/sound/sampled/AudioSystem' not in disassembly
        assert all(m['owner']!='javax/sound/sampled/AudioSystem' for m in methods)
        closure.append(dict(className=name,constantPoolReferences=sorted(refs),
            unusedConstantPoolClassNames=sorted(unknown),
            instructionListing=commands[-1]['log'],audioSystemRuntimeReferenceFound=False))"""
assert source.count(old)==1;source=source.replace(old,new)
target.write_text(source)
print('Created v2; v1 rejected only a conservative unused-constant-pool reference.')
