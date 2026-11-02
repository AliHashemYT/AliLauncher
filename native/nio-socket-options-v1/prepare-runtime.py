"""Create a separate4417-entry recipe without changing accepted TCP sources."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
target=Path(__file__).with_name('build-runtime.py');assert not target.exists()
text=(ROOT/'native/nio-tcp-v1/build-runtime.py').read_text().replace('hotspot-nio-tcp-v1.json','hotspot-nio-options-v1.json').replace('nio-tcp','nio-options').replace('1.38','1.39')
def edit(a,b,count=1):
 global text
 assert text.count(a)==count,(a,text.count(a));text=text.replace(a,b)
edit("read('nio-options-build-v1.json');reference=read('nio-options-reference-v1.json')","read('nio-socket-options-build-v1.json');reference=read('nio-socket-options-reference-v1.json')")
edit("read('hotspot-nio-selector-v1.json')","read('hotspot-nio-tcp-v1.json')")
edit("native['bindingCount']==37 and native['addedBindingCount']==17 and reference['checks']==280","native['bindingCount']==2 and reference['checks']==255")
edit("bind(ROOT/'artifacts/nio-options-build-v1.json')","bind(ROOT/'artifacts/nio-socket-options-build-v1.json')",count=2)
text=text.replace('==4398','==4415').replace("added=native['addedBindings'];assert len(added)==17","added=native['nativeBindings'];assert len(added)==2").replace('nio_tcp_symbol_','nio_option_symbol_')
edit("archive=native['archive'];bind(archive['path'],archive);replaced=native['replacedArchive'];bind(replaced['path'],replaced)\n    assert c.count(replaced['path'])==1 and replaced in prior['nativeArchives'];c[c.index(replaced['path'])]=archive['path']","archive=native['archive'];bind(archive['path'],archive)\n    assert archive['path'] not in c;c.insert(c.index(old['activeJvmArchive']['path']),archive['path'])")
edit("bind(ROOT/'artifacts/nio-options-reference-v1.json')","bind(ROOT/'artifacts/nio-socket-options-reference-v1.json')")
edit("bind(ROOT/'artifacts/hotspot-nio-selector-v1.json')","bind(ROOT/'artifacts/hotspot-nio-tcp-v1.json')")
edit("staticBindings=4415,preservedBindings=4398,addedBindings=added,replacedArchive=replaced","staticBindings=4417,preservedBindings=4415,addedBindings=added")
text=text.replace('strict_linked_current_vm_with_seventeen_tcp_bindings','strict_linked_current_vm_with_two_socket_option_bindings')
text=text.replace('bindings=4415','bindings=4417')
text=text.replace('Extend4398 bindings with17 TCP entries; replace only the extended Net archive.','Extend4415 bindings with2 socket-option entries; preserve the TCP archive.')
text=text.replace('Strict current-runtime link of the real TCP/channel closure. All4398 registry rows preserved;17 added. The old Net initializer unit is extended in a replacement archive containing exact old queue/pipe objects. No VM/image/firmware dependency change. Target TCP/TLS unverified.','Strict current-runtime link of the real socket-option closure. All4415 registry rows preserved;2 added alongside the existing TCP archive. No VM/image/firmware dependency change. Target option/DNS/TLS behavior remains unverified.')
target.write_text(text);print(target)
