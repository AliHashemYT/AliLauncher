# GPU 1.47 delivery tools

Selected package: `package.py`. Selected staging: `stage-v2.py`, which uses
`freeze_146.py` and the five-case `test-freeze-146.py` reference. Original
copied staging/freezer tools remain unselected because they retained the old
ancestor-version guard. No completed prior source/report is changed.

The new stage validates the historical 1.46 package with its original gates,
requires its actual rejected timeout receipt, then checks the exact fixture/
JNI-object/hash-preflight delta. Every unchanged Java payload, VM/image/registry,
native graphics/audio/input object, compiler flag and deadline is preserved.
Prior frozen input bytes are reused only after fresh hashing. Upload refuses
an existing destination and requires a full readback hash match.

The new receiver also preserves an unjoined timeout summary as a negative
record and rejects it before any success checks. It requires all eight entry
checkpoint markers in addition to the retained session assertions. Static/host
tests and uploaded files do not establish console gameplay.
