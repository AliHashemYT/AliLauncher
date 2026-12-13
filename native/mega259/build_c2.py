"""AliLauncher by AliHashemYT. 2.59: give the C2 game a 512 MiB native malloc pool.

2.58 PS4 run 1797150446187838: C2 reached DataFixerUpper bootstrap (Java heap healthy,
10 GCs) then HotSpot aborted: "Native memory allocation (malloc) failed ... ChunkPool"
while C2 compiled ASM ClassReader::readCode. The C2 executable links the C1 game's
native_heap.o, which sets sceLibcHeapSize = 256 MiB. C2's compiler arenas need more.
Only the C2 executable changes; the C1 game keeps its proven 256 MiB policy."""
from pathlib import Path
import sys, runpy, shutil, re
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run
helpers = runpy.run_path(str(HERE.parent/'mega254/build_games.py'))
receipt, swap = helpers['receipt'], helpers['swap']
MIB = 1024*1024

def checked(cmd,out,label):
    row = run(cmd,out,label); assert not row['exitCode'], row['log']['path']; return row

def main():
    old = receipt('game-c2-258.json')
    assert bind(old['executable']['path']) == old['executable']
    out = output('alilauncher-c2-game259')
    link = list(old['link']['command'])
    original = next(s for s in link if s.endswith('native_heap.o'))
    data = Path(original).read_bytes()
    old_fields = (256*MIB).to_bytes(8,'little') + (1).to_bytes(4,'little')
    new_fields = (512*MIB).to_bytes(8,'little') + (1).to_bytes(4,'little')
    assert data.count(old_fields) == 1 and data.count(b'"requestedArenaBytes":268435456') == 1
    patched = data.replace(old_fields,new_fields).replace(b'"requestedArenaBytes":268435456',b'"requestedArenaBytes":536870912')
    heap = out/'native_heap_c2.o'
    heap.write_bytes(patched)
    steps = [checked([LLVM/'llvm-objdump.exe','-s','-j','.data',heap],out,'inspect-heap-object')]
    assert '00000020 00000000 01000000' in Path(steps[0]['log']['path']).read_text()
    swap(link,original,heap)
    elf = out/'game-c2.elf'
    swap(link,old['executable']['path'],elf)
    steps.append(checked(link,out,'link-c2'))
    syms = checked([LLVM/'llvm-nm.exe','--defined-only',elf],out,'final-symbols'); steps.append(syms)
    names = Path(syms['log']['path']).read_text()
    m = re.search(r'^([0-9a-f]+) [Dd] sceLibcHeapSize$',names,re.M)
    assert m and re.search(r'\bT VerifyClassForMajorVersion$',names,re.M)
    # Read the linked value back from the ELF (section-relative via llvm-objdump).
    addr = int(m[1],16)
    dump = checked([LLVM/'llvm-objdump.exe','-s',f'--start-address={addr:#x}',f'--stop-address={addr+8:#x}',elf],out,'read-linked-heap-size')
    assert '00000020 00000000' in Path(dump['log']['path']).read_text(), 'linked sceLibcHeapSize is not 512 MiB'
    steps.append(dump)
    stat = checked([LLVM/'llvm-objdump.exe','-d','--disassemble-symbols=_ZN2os4statEPKcP4stat',elf],out,'check-linked-stat-delegation')
    asm = Path(stat['log']['path']).read_text(); assert '<stat>' in asm and 'jmp' in asm and 'callq' not in asm
    steps.append(stat)
    report('game-c2-259.json',dict(executable=bind(elf),link=steps[1],commands=steps,base=old['executable'],
           nativeHeapBytes=512*MIB,heapObject=bind(heap),originalHeapObject=bind(original),physicalTested=False))

if __name__=='__main__': main()
