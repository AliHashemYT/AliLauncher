"""AliLauncher - created and maintained by AliHashemYT. 2.77: native memory for the graphics driver when the PS4 is almost full.

The shader crash of 2.76 (26.4, Iris, Complementary): a memory request of the driver's compiler failed, a table could not grow, and the
driver went on without saying so. shader/compile_shaders.c shows the same crash on a PC when large requests fail (FAIL_AT). This is the
malloc side of orbis-compat with these changes:
- When no block of 128 MiB is left, it takes 64, 32 ... 2 MiB, as long as the request fits. Before, up to 127 MiB stayed unused.
- Up to 2 GiB in total (was 1.5) and 64 blocks (was 12).
- If there is still nothing, it waits up to 3 seconds for another thread to give memory back, and tries again.
- Every block and every failure is one line in /data/ps4java/port25/native-memory.log, with what the PS4 has left.
usage: build(out, run) from build_games.py, or python build_memory.py for the PC test."""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
COMPAT = Path('D:/PS4-Java-Builds/gpu-sources/orbis-compat-91732677835cbe35f6da1f35464a2fb0352996db')


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)


def source():
    t = (COMPAT / 'src/orbis_mmap.cpp').read_text(encoding='utf8')
    t = once(t, '#include <sys/mman.h>\n', '#include <sys/mman.h>\n\n#include <cstdint>\nextern "C" unsigned long long ali277_direct_left(unsigned long long,unsigned long long);\nextern "C" void ali277_memory_line(const char*,unsigned long long,unsigned long long,unsigned long long,unsigned long long);\n')
    t = once(t, 'constexpr uint32_t MaxCarves  = 12;\nconstexpr uint64_t DirectCap  = uint64_t(MaxCarves)*CarveBytes;', 'constexpr uint32_t MaxCarves  = 64;\nconstexpr uint64_t DirectCap  = 2048ull*1024*1024;')
    t = once(t, 'bool addCarveLocked(uint64_t need) {', '''// What the PS4 still has: the largest piece of direct memory.
uint64_t directLeft() {
  return ali277_direct_left(sceKernelGetDirectMemorySize(),DirectAlign);
  }

bool addCarveLocked(uint64_t need, uint64_t step) {''')
    t = once(t, 'alignUp(need>CarveBytes ? need : CarveBytes,DirectAlign)', 'alignUp(need>step ? need : step,DirectAlign)')
    t = once(t, '  heldBytes.store(held+len,std::memory_order_relaxed);\n', '  heldBytes.store(held+len,std::memory_order_relaxed);\n  ali277_memory_line("block",len,held+len,liveBytes.load(std::memory_order_relaxed),directLeft());\n')
    t = once(t, '''    if(out==nullptr && addCarveLocked(want))
      out = allocInLocked(carve[carves-1],want);
''', '''    for(uint64_t step=CarveBytes; out==nullptr && step>=DirectAlign; step/=2) {
      if(addCarveLocked(want,step))
        out = allocInLocked(carve[carves-1],want);
      else if(want>=step)
        break;
      }
''')
    # The wait is outside the lock, so that other threads can give memory back meanwhile.
    t = once(t, 'void* mapOwned(size_t len) {\n', 'void* mapOnce(size_t len, bool last) {\n')
    t = once(t, '      } else {\n      fallbackCalls', '      } else if(last) {\n      fallbackCalls')
    t = once(t, '  return mmap(nullptr,len,OwnedProt,OwnedFlags,-1,0);\n  }\n', '''  // Small requests go to the small pool at once, as before; large ones only when waiting did not help.
  if(!last && len>=1024*1024)
    return nullptr;
  void* flexible = mmap(nullptr,len,OwnedProt,OwnedFlags,-1,0);
  if(flexible==MAP_FAILED && !last)
    return nullptr;
  ali277_memory_line(flexible==MAP_FAILED ? "FAILED" : "small pool",want,heldBytes.load(std::memory_order_relaxed),liveBytes.load(std::memory_order_relaxed),directLeft());
  return flexible;
  }

void* mapOwned(size_t len) {
  for(int i=0; i<60; ++i) {
    if(void* p = mapOnce(len,false))
      return p;
    if(i==0)
      ali277_memory_line("waiting",len,heldBytes.load(std::memory_order_relaxed),liveBytes.load(std::memory_order_relaxed),directLeft());
    sceKernelUsleep(50000);
    }
  return mapOnce(len,true);
  }
''')
    return t


COMMAND = ['--target=x86_64-pc-freebsd12-elf', *['-D__PS4__', '-DPS4', '-D__ORBIS__', '-D_BSD_SOURCE=1'], '-funwind-tables', '-include', 'orbis_prefix.h', '-std=c++17', '-fPIC', '-O2']


def build(out, run, clang, toolchain):
    """orbis_mmap277.o and memory_line.o for the PS4, put in front of the archive that has the old one. The old source gives the
    object of that archive with the same command first."""
    out, toolchain = Path(out), Path(toolchain); made = []

    def one(p, o): run([clang, *COMMAND, '-isysroot', toolchain, '-isystem', toolchain / 'include/c++/v1', '-isystem', COMPAT / 'include', '-isystem', toolchain / 'include', '-c', p, '-o', o], out, 'compile-' + o.stem); return o
    control = one(COMPAT / 'src/orbis_mmap.cpp', out / 'control_mmap.o'); text = lambda p: subprocess.run([str(Path(clang).with_name('llvm-objdump.exe')), '-d', '--no-show-raw-insn', str(p)], capture_output=True, text=True, check=True).stdout.split('Disassembly', 1)[1]
    assert text(control) == text(COMPAT / 'build/orbis_mmap.o'), 'the toolchain makes another orbis_mmap.o now'
    src = out / 'orbis_mmap277.cpp'; src.write_text(source(), encoding='utf8')
    for p in (src, HERE / 'memory_line.cpp'): made.append(one(p, out / (p.stem + '.o')))
    return made


def test(work):
    """The real file against a PS4 made of 300 MiB direct and 4 MiB small memory."""
    bin = Path('H:/JAVA PS4/.deps/llvm-mingw-20250709-ucrt-x86_64/bin'); work = Path(work) / 'memory'; stub = work / 'stub/sys'; stub.mkdir(parents=True, exist_ok=True)
    (stub / 'mman.h').write_text('#pragma once\n#include <sys/types.h>\n#include <cstdint>\n#include <cstddef>\n#define PROT_READ 1\n#define PROT_WRITE 2\n#define MAP_PRIVATE 2\n#define MAP_ANON 0x1000\n#define MAP_FAILED ((void*)-1)\n'
                                 '#define ORBIS_KERNEL_WB_ONION 0\n#define ORBIS_KERNEL_PROT_CPU_RW 2\nextern "C" {void* mmap(void*,size_t,int,int,int,off_t);int munmap(void*,size_t);int madvise(void*,size_t,int);int sceKernelUsleep(unsigned);'
                                 'uint64_t sceKernelGetDirectMemorySize();int32_t sceKernelAllocateDirectMemory(off_t,off_t,size_t,size_t,int,off_t*);int32_t sceKernelMapDirectMemory(void**,size_t,int,int,off_t,size_t);int32_t sceKernelReleaseDirectMemory(off_t,size_t);int sceKernelMunmap(void*,size_t);}\n')
    (work / 'orbis_mmap277.cpp').write_text(source(), encoding='utf8'); exe = work / 'memory_test.exe'
    subprocess.run([str(bin / 'x86_64-w64-mingw32-clang++.exe'), '-std=c++17', '-O1', '-static', '-D_FILE_OFFSET_BITS=64', '-U__STRICT_ANSI__', '-I', str(work / 'stub'), '-I', str(COMPAT / 'include'), str(work / 'orbis_mmap277.cpp'), str(HERE / 'memory_test.cpp'), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)


if __name__ == '__main__': test(sys.argv[1])
