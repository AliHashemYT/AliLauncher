from pathlib import Path
H=Path(__file__).parent;R=H.parents[1];O=R/'native/minecraft-c1-v183'
for name in ['evidence.py','collect_v3.py','collect-all-v3.py','collect-klog.py','test_evidence.py']:
 t=(O/name).read_text().replace('1.83','1.85').replace('v183','v185').replace('minecraft-c1-v185','launcher-v185').replace('minecraft-c1-delivery-1.85-v1.json','native-launcher-delivery-1.85-v1.json')
 # Keep read-only records on the large build drive.
 t=t.replace('D:/PS4-Java-Builds','H:/PS4-Java-Builds')
 if name=='collect_v3.py':t=t.replace('from build import ROOT,bind','from common import ROOT,bind')
 (H/name).write_text(t)
