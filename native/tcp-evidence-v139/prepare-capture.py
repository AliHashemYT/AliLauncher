"""Create a separate stable-raw-log helper from the accepted selector reader."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
target=Path(__file__).with_name('capture.py')
assert not target.exists()
text=(ROOT/'native/selector-evidence-v138/capture.py').read_text().replace('1.38','1.39').replace('v138','v139')
assert text.count("'javaSelector','workerJoined'")==1
target.write_text(text.replace("'javaSelector','workerJoined'","'javaSelector','javaTcp','workerJoined'"))
print(target)
