"""Include current diagnostic paths in the explicit metadata projection."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;target=HERE/'preflight-session-metadata-v2.py';assert not target.exists()
text=(HERE/'preflight-session-metadata.py').read_text().replace('audio-format-session-metadata-preflight-v141.json','audio-format-session-metadata-preflight-v141-v2.json')
anchor="    additions={'runtime/lib/modules':s['runtimeImage'],**s['audioFormatPayloads']}"
assert text.count(anchor)==1
text=text.replace(anchor,"    for key in ('managementImageBuild','classLoadLogPath','classLoadLogOption','classLoadLogCollectionLimit'):report[key]=s[key]\n"+anchor)
target.write_text(text);print(target)
