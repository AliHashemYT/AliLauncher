"""Create a corrected delivery derivation without mutating the initial scaffold."""
from pathlib import Path

HERE=Path(__file__).resolve().parent
target=HERE/'record-delivery-v2.py'
assert not target.exists()
source=(HERE/'record-delivery.py').read_text()
changes={
    "read('nio-options-build-v1.json')":"read('nio-socket-options-build-v1.json')",
    "read('nio-options-reference-v1.json')":"read('nio-socket-options-reference-v1.json')",
    "read('nio-options-java-probe-v1.json')":"read('nio-options-java-probe-v2.json')",
    "read('nio-options-java-session-reference-v1.json')":"read('nio-options-java-session-reference-v2.json')",
    "assert probe['expectedChecks']==wrapper['expectedChecks']==41 and len(wrapper['cases'])==4":
    "assert probe['expectedChecks']==wrapper['expectedChecks']==41 and len(wrapper['cases'])==4\n"
    "    assert probe['hostSocketsUsed'] and not probe['hostLoopbackUsed'] and not probe['externalNetworkUsed']\n"
    "    assert wrapper['probeBuild']==s['optionsProbeBuild']==binding(ROOT/'artifacts/nio-options-java-probe-v2.json')\n"
    "    assert s['optionsSessionReference']==binding(ROOT/'artifacts/nio-options-java-session-reference-v2.json')",
    "assert prior['bsdSelectorAndPipeVerifiedOnPs4'] and prior['runId']=='2039454'":
    "assert prior['bsdSelectorAndPipeVerifiedOnPs4'] and prior['tcpTransportVerifiedOnPs4'] and prior['runId']=='2039454'"
}
for old,new in changes.items():
    assert source.count(old)==1,old
    source=source.replace(old,new)
target.write_text(source)
print('Created corrected delivery derivation: '+str(target))
