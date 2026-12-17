// AliLauncher by AliHashemYT. PC test of orbis_mmap277.cpp: a PS4 with 300 MiB of direct memory and a small pool of 4 MiB.
#include <windows.h>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <string>
#include <thread>
#include <vector>
static const uint64_t TOTAL = 300ull << 20; static uint64_t used, small_used; static std::atomic<int> sleeps{0}; static std::string log_text; static std::atomic_flag guard = ATOMIC_FLAG_INIT;
#define CHECK(x) do { if (!(x)) { printf("FAILED line %d: %s\n", __LINE__, #x); exit(1); } } while (0)
extern "C" {
void orbis_log(const char*, ...) {}
uint64_t sceKernelGetDirectMemorySize() { return TOTAL; }
int32_t sceKernelAllocateDirectMemory(off_t, off_t, size_t n, size_t, int, off_t* p) { if (used + n > TOTAL) return 0x80020023; *p = off_t(used); used += n; return 0; }
int32_t sceKernelMapDirectMemory(void** p, size_t n, int, int, off_t, size_t) { *p = VirtualAlloc(nullptr, n, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE); return *p ? 0 : 1; }
int32_t sceKernelReleaseDirectMemory(off_t, size_t) { return 0; }
int sceKernelMunmap(void*, size_t) { return 0; }
unsigned long long ali277_direct_left(unsigned long long, unsigned long long) { return TOTAL - used; }
int sceKernelUsleep(unsigned us) { sleeps++; Sleep(us / 1000); return 0; }
void* mmap(void*, size_t n, int, int, int, off_t) { if (small_used + n > (4u << 20)) return (void*)-1; small_used += n; return VirtualAlloc(nullptr, n, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE); }
int munmap(void*, size_t n) { small_used -= n; return 0; }
int madvise(void*, size_t, int) { return 0; }
void ali277_memory_line(const char* w, unsigned long long b, unsigned long long h, unsigned long long l, unsigned long long r) { char t[200]; snprintf(t, sizeof(t), "%s %llu KiB held %llu MiB in use %llu MiB left %llu MiB\n", w, b >> 10, h >> 20, l >> 20, r >> 20); while (guard.test_and_set()) {} log_text += t; guard.clear(); }
void* __mmap(void*, size_t, int, int, int, off_t); int __munmap(void*, size_t);
}
static void* get(size_t n) { void* p = __mmap(nullptr, n, 3, 0x1002, -1, 0); return p == (void*)-1 ? nullptr : p; }
int main() {
    std::vector<void*> all; const size_t M = 1 << 20;
    // 300 MiB: two blocks of 128, then 32, 8 and 4. The old code stopped at 256.
    size_t got = 0; while (got < 300 * M) { void* p = get(2 * M); CHECK(p); for (size_t i = 0; i < 2 * M; i += 4096) CHECK(!((char*)p)[i]); memset(p, 0x5a, 2 * M); all.push_back(p); got += 2 * M; }
    CHECK(sleeps == 0 && used == TOTAL); printf("%s", log_text.c_str()); log_text.clear();
    // Full: another thread gives memory back while this one waits. No failure, and the memory is clean.
    std::thread t([&] { Sleep(400); CHECK(!__munmap(all[10], 2 * M)); all[10] = nullptr; });
    char* p = (char*)get(2 * M); t.join(); CHECK(p && sleeps > 0); for (size_t i = 0; i < 2 * M; i++) CHECK(!p[i]); all[10] = p; printf("waited %d times, then got it\n", int(sleeps));
    // Small requests use the small pool without waiting.
    int s = sleeps; void* q = get(256 * 1024); CHECK(q && sleeps == s && small_used == 256 * 1024); CHECK(!__munmap(q, 256 * 1024));
    // Nothing comes back: a clean failure after 3 seconds, as before.
    DWORD a = GetTickCount(); CHECK(!get(8 * M)); DWORD d = GetTickCount() - a; CHECK(d > 2500 && d < 6000); printf("%s", log_text.c_str());
    // Four threads at once, each in its own memory.
    for (auto x : all) CHECK(!__munmap(x, 2 * M));
    std::vector<std::thread> w; for (int k = 1; k <= 4; k++) w.emplace_back([k] { for (int r = 0; r < 3000; r++) { size_t n = (256 + (r * 37 + k * 101) % 3000) * 1024; auto c = (unsigned char*)get(n); CHECK(c && !c[0] && !c[n - 1]); memset(c, k, n); CHECK(c[n / 2] == k && c[n - 1] == k); CHECK(!__munmap(c, n)); } });
    for (auto& x : w) x.join();
    CHECK(get(100 * M)); printf("MEMORY277_OK\n"); return 0;
}
