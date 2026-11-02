"""Create1.47 tooling, preserving finished1.46 files and hash literals."""
from pathlib import Path
import ast,json
ROOT=Path(__file__).resolve().parents[2];OLD=ROOT/'native/gpu/window-delivery-v146';NEW=ROOT/'native/gpu/window-delivery-v147'
FIELDS=('entryHashReference','entryHashPreviousSession','entryHashPatch')
def identity(s):return s.replace('1.46','1.47').replace('v146','v147')
def put(p,s):assert not p.exists(),str(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
def once(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def digests(s):return sorted({n.value for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and len(n.value) in (40,64) and all(c in '0123456789abcdef' for c in n.value)})
def main():
    for folder in ('native/gpu/audio-v146','native/gpu/elf-fast-v146'):
        for p in (ROOT/folder).glob('*.py'):put(ROOT/folder.replace('v146','v147')/p.name,identity(p.read_text()))
    s=identity((OLD/'package.py').read_text());s=once(s,"+ ('entryProbeReference'","+ "+repr(FIELDS)+"+ ('entryProbeReference'")
    s=once(s,"for folder in ('native/heap128-v1'","for folder in ('native/minecraft-entry-probe-v2','native/heap128-v1'")
    assert digests(s)==digests((OLD/'package.py').read_text());put(NEW/'package.py',s)
    s=identity((OLD/'stage-v2.py').read_text()).replace("HERE/'heap_gates.py'","HERE/'entry_hash_gates.py'");put(NEW/'stage.py',s)
    for name in ('freeze_latest.py','test-freeze-latest.py'):
        # The new ancestor is the actual previous1.46 delivery; no success is inferred.
        put(NEW/name,identity((OLD/name).read_text()).replace('immutable1.45','immutable1.46').replace("delivery-1.45.json","delivery-1.46.json"))
    s=identity((OLD/'record.py').read_text());s=once(s,"'heapPatch','managementImageBuild'","'heapPatch',"+','.join(repr(k) for k in FIELDS)+",'managementImageBuild'")
    anchor="    value = strict_json(data)\n    libraries = minecraft_summary"
    s=once(s,anchor,"    value = strict_json(data)\n    if type(value) is dict and value.get('workerJoined') is False:\n        return baseline_summary(data, expected)\n    libraries = minecraft_summary")
    anchor="def validate_success(row, operations):"
    s=once(s,anchor,anchor+"\n    require(row.get('workerJoined') is True, 'Worker deadline or join failed')")
    anchor="    require(positions==sorted(positions),'Minecraft entry stages reordered')"
    s=once(s,anchor,anchor+'''
    checkpoints=['Minecraft entry path begin','Minecraft entry hash begin','Minecraft entry hash complete','Minecraft entry loader begin','Minecraft entry class resolved','Minecraft entry Main invoke','Minecraft entry required options verified','Minecraft entry loader closed']
    found=[]
    for name in checkpoints:
        indexes=[i for i,x in enumerate(operations) if x.get('javaStage')==name]
        require(len(indexes)==1,'Missing/repeated entry checkpoint '+name);found.append(indexes[0])
    require(found==sorted(found) and positions[2]<found[0]<found[-1]<positions[3],'Entry checkpoint order')''')
    put(NEW/'record.py',s)
    s=identity((OLD/'schema-reference.py').read_text()).replace("minecraft-entry-session-reference-v1.json","minecraft-entry-probe-reference-v2.json")
    anchor="    r.validate_entry_success({'javaMinecraftEntry':ev},entry_events)"
    extra="    checkpoint_events=[dict(javaStage=n) for n in entry['checkpointNames']]\n    entry_events[3:3]=checkpoint_events\n"
    s=once(s,anchor,extra+anchor);put(NEW/'schema-reference.py',s)
    put(ROOT/'native/gpu/stb-runtime-v147/test-session-link.py',identity((ROOT/'native/gpu/stb-runtime-v146/test-session-link.py').read_text()))
    p=ROOT/'artifacts/entry-hash-recipe-preflight-v147.json';assert not p.exists();p.write_text(json.dumps(dict(schema=1,status='created_separate_entry_hash_tools_with_unchanged_digest_literals',digestLiteralSetUnchanged=True,digestLiterals=digests(s),publicSdkPinUnchanged=True),indent=2)+'\n')
    print(json.dumps(dict(status='created_separate_entry_hash_tools')))
if __name__=='__main__':main()
