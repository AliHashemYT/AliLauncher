"""Create1.41 capture/delivery helpers; no remote input or console success claim."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
target=HERE/'capture.py';assert not target.exists()
text=(ROOT/'native/options-evidence-v140/capture.py').read_text().replace('1.40','1.41').replace('v140','v141')
assert text.count("'javaOptions','workerJoined'")==1
target.write_text(text.replace("'javaOptions','workerJoined'","'javaOptions','javaAudioFormat','workerJoined'"))
print(target)
