"""Derive the1.40 evidence reader; positive status still requires the actual run."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
target=HERE/'record-success.py';assert not target.exists()
text=(ROOT/'native/tcp-evidence-v139/record-success.py').read_text()
text=text.replace('1.39','@NEW@').replace('1.38','1.39').replace('@NEW@','1.40').replace('v139','v140').replace('2039454','1692973')
text=text.replace("RECEIPT=Path('D:/PS4-Java-Builds/gpu-window-console-1.40/run-20261019T054336389763Z/console-receipt.json')", "RECEIPT=None")
text=text.replace("def main():\n target=", "def main():\n import argparse\n parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--receipt',type=Path,required=True);args=parser.parse_args();RECEIPT=args.receipt.resolve()\n target=")
text=text.replace('launcher-progress-tcp-1.40-success.json','launcher-progress-options-1.40-success.json')
text=text.replace("assert old['runId']=='1882680' and old['bsdSelectorAndPipeVerifiedOnPs4']", "assert old['runId']=='2039454' and old['bsdSelectorAndPipeVerifiedOnPs4'] and old['tcpTransportVerifiedOnPs4']")
anchor=" assert s['javaXml']['result']==16"
assert text.count(anchor)==1
text=text.replace(anchor," assert s['javaOptions']==dict(code=0,result=41,invoked=True,returned=True,localFramePushed=True,localFramePopped=True,exceptionType='')\n"+anchor)
text=text.replace("p=ROOT/'artifacts/nio-tcp-java-probe-v1.json';probe=json.loads(p.read_text());assert probe['expectedChecks']==32", "p=ROOT/'artifacts/nio-options-java-probe-v2.json';probe=json.loads(p.read_text());assert probe['expectedChecks']==41 and probe['hostSocketsUsed'] and not probe['hostLoopbackUsed']")
text=text.replace('tcpProbe=binding(p)','optionsProbe=binding(p)')
text=text.replace('tcpAssertions=32,selectedCombinedAssertions=199','tcpAssertions=32,optionsAssertions=41,selectedCombinedAssertions=240')
text=text.replace('checks=199','checks=240').replace('passed_native_ipv4_tcp_channel_and_preserved_combined_session','passed_native_ipv4_socket_options_and_preserved_combined_session')
text=text.replace('ipv4_tcp_channel_and_combined_native_session_verified_on_ps4','ipv4_socket_options_and_combined_native_session_verified_on_ps4')
text=text.replace('tcpTransportVerifiedOnPs4=True','tcpTransportVerifiedOnPs4=True,socketOptionsVerifiedOnPs4=True')
text=text.replace("remaining=['Additional socket options and runtime error paths'", "remaining=['Remaining game-required Java classes and runtime error paths'")
text=text.replace('docs/native-tcp-1.40-source.md','docs/native-socket-options-1.40-source.md').replace('docs/native-tcp-1.40-delivery.md','docs/native-socket-options-1.40-delivery.md')
start=text.index("  scope='Actual package/build/run-associated bytes")
end=text.index("\n target.write_text",start)
text=text[:start]+"  scope='Actual package/build/run-associated bytes satisfy every old gate plus41 socket-option checks on unconnected IPv4 sockets through the BSD provider. TCP32, selector40, prior127, management19, GPU/input/PCM and clean VM shutdown pass in this run. Tested no-delay, keepalive, reuse, buffer hints, linger, Java validation and close behavior; no general IP/multicast/IPv6 option claim. DNS/TLS/entropy, complete error races, repeated stability, game startup/JIT/performance and whole-stack reproducibility remain unverified.')"+text[end:]
assert 'RECEIPT=None' in text and 'selectedCombinedAssertions=240' in text
target.write_text(text);print(target)
