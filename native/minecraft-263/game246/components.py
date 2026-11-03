"""AliLauncher by AliHashemYT. Callable JNI entries exclude a build marker."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
MARKER='JNI_OnLoad_dynamic_net'
def main():
    source=ROOT/'artifacts/minecraft263-network-components-v245.json';old=json.loads(source.read_text(encoding='utf8'))
    for row in [old['archive'],*[r['source'] for r in old['units']],*[r['object'] for r in old['units']]]:assert bind(row['path'])==row
    names=old['symbols'];assert names.count(MARKER)==1 and 'JNI_OnLoad_net' in names
    filtered=[n for n in names if n!=MARKER];assert len(filtered)==64
    report('minecraft263-network-components-v246.json',dict(old,symbols=filtered,allExportedSymbolsIncludingBuildMarker=names,excludedStaticBuildMarkers=[MARKER],baseline245=bind(source),status='unchanged_network_archive_with_callable_registry_inventory_corrected',physicalPs4Tested=False))
if __name__=='__main__':main()
