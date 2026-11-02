"""Create an isolated outcome derivation for the actual full1.39 receipt."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
target=Path(__file__).with_name('record-success.py');assert not target.exists()
text=(ROOT/'native/selector-evidence-v138/record-success.py').read_text().replace('1.38','@NEW@').replace('1.37','1.38').replace('@NEW@','1.39').replace('v138','v139').replace('1882680','2039454').replace('2013879','1882680')
text=text.replace('run-20261019T044147807414Z','run-20261019T054336389763Z')
text=text.replace('launcher-progress-selector-1.39-success.json','launcher-progress-tcp-1.39-success.json')
text=text.replace("assert s['javaSelector']==dict(code=0,result=40,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')","assert s['javaSelector']==dict(code=0,result=40,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')\n assert s['javaTcp']==dict(code=0,result=32,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')")
text=text.replace("and old['xmlVerifiedOnPs4']","and old['bsdSelectorAndPipeVerifiedOnPs4']")
text=text.replace("artifacts/nio-selector-java-probe-v2.json","artifacts/nio-tcp-java-probe-v1.json").replace("probe['expectedChecks']==40","probe['expectedChecks']==32")
text=text.replace('passed_native_bsd_selector_pipe_and_preserved_combined_session','passed_native_ipv4_tcp_channel_and_preserved_combined_session')
text=text.replace('bsd_selector_pipe_and_combined_native_session_verified_on_ps4','ipv4_tcp_channel_and_combined_native_session_verified_on_ps4')
text=text.replace('selectorAssertions=40,selectedCombinedAssertions=167','selectorAssertions=40,tcpAssertions=32,selectedCombinedAssertions=199')
text=text.replace("selectorProbe=binding(p)","tcpProbe=binding(p)")
text=text.replace('selectorWakupCleanupVerifiedInThisRun=True','selectorWakeupCleanupVerifiedInThisRun=True')
text=text.replace('tcpTransportVerifiedOnPs4=False','tcpTransportVerifiedOnPs4=True')
text=text.replace("['Actual Java TCP/channel transport and error handling'","['Additional socket options and runtime error paths'")
text=text.replace("docs/native-selector-1.39-source.md","docs/native-tcp-1.39-source.md").replace("docs/native-selector-1.39-delivery.md","docs/native-tcp-1.39-delivery.md")
text=text.replace("checks=167","checks=199")
start=text.index("  scope='Actual package/build/run-associated bytes");end=text.index("')",start)
text=text[:start]+"""  scope='Actual package/build/run-associated bytes satisfy every old receiver gate plus the32-check source Java TCP fixture requiring the real BSD KQueue provider. Two IPv4 loopback cycles establish nonblocking connection/accept, address identity, bidirectional/scatter-gather data, empty read, half-close EOF and cleanup in this run. Selector40, prior127, management19, GPU/input/PCM and VM shutdown pass. External networking, DNS/TLS/entropy, socket options, complete error races, repeated stability, game startup/JIT/performance and whole-stack reproducibility remain unverified."""+text[end:]
target.write_text(text);print(target)
