"""Fail future releases when the caller, linked runtime guard and packaged image diverge."""
from common import ROOT,HERE,bind
from pathlib import Path
import json,re
bp=ROOT/'artifacts/native-launcher-build-2.12-v2.json';build=json.loads(bp.read_text());cp=ROOT/'artifacts/runtime-image-contract-2.12-v2.json';contract=json.loads(cp.read_text())
image=build['minecraftLaunchPayloads']['runtime/lib/modules'];assert bind(image['path'])==image and image==contract['image']
assert build['activeJvmArchive']==contract['archive']and bind(contract['archive']['path'])==contract['archive']
assert build['primitivesSource']==contract['source']and bind(contract['source']['path'])==contract['source']
source=Path(contract['source']['path']).read_text();pin=int(re.search(r'const uint64_t pinned_image_bytes = (\d+)ULL;',source)[1]);assert pin==image['bytes']
out=Path(build['outputDirectory']);header=(out/'zero_probe_inputs.h').read_text();assert image['sha256']in header and re.search(r'PS4JAVA_ZERO_IMAGE_BYTES (\d+)ULL',header)[1]==str(pin)
link=next(row['command']for row in build['commands']if '-pie'in row['command']);assert link.count(contract['archive']['path'])==1 and contract['oldArchive']['path']not in link
mapping=Path(build['linkMap']['path']).read_text();assert Path(contract['archive']['path']).name+'(zero-hotspot-primitives.o)'in mapping
assert 'ps4jvm_configure_zero_runtime'in mapping
row=dict(schema=1,status='linked_inner_pin_outer_header_and_packaged_image_contract_match',build=bind(bp),contract=bind(cp),image=image,linkedArchive=contract['archive'],expectedBytes=pin,physicalPs4Verified=False)
target=ROOT/'artifacts/runtime-image-contract-integration-2.12-v2.json';assert not target.exists();target.write_text(json.dumps(row,indent=2)+'\n');print(target)
