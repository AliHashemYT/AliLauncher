// AliLauncher by AliHashemYT. One line per event for native-memory.log. Called from inside malloc: no allocation, no stdio, no locks.
#include <cstddef>
#include <cstdint>
#include <atomic>
#include <orbis/libkernel.h>
// The SDK's header has the last two as numbers; the kernel writes through them.
extern "C" int32_t available(int64_t from, int64_t to, size_t align, int64_t* at, size_t* size) __asm__("sceKernelAvailableDirectMemorySize");
extern "C" unsigned long long ali277_direct_left(unsigned long long end, unsigned long long align) {
    int64_t at = 0; size_t size = 0; return available(0, int64_t(end), size_t(align), &at, &size) == 0 ? size : 0;
}
static std::atomic<int> ali277_lines{0};
static char* put(char* p, const char* s) { while (*s) *p++ = *s++; return p; }
static char* put(char* p, unsigned long long v) { char t[24]; int n = 0; do { t[n++] = char('0' + v % 10); v /= 10; } while (v); while (n) *p++ = t[--n]; return p; }
extern "C" void ali277_memory_line(const char* what, unsigned long long bytes, unsigned long long held, unsigned long long live, unsigned long long left) {
    const int n = ali277_lines.fetch_add(1, std::memory_order_relaxed);
    if (n >= 200) return;
    char t[220], *p = t;
    p = put(p, what); p = put(p, " "); p = put(p, bytes >> 10); p = put(p, " KiB, held "); p = put(p, held >> 20); p = put(p, " MiB, in use "); p = put(p, live >> 20);
    p = put(p, " MiB, largest piece left on the PS4 "); p = put(p, left >> 20); p = put(p, " MiB\n");
    // create + write + append; the first line of a run empties the file
    const int f = sceKernelOpen("/data/ps4java/port25/native-memory.log", 0x0201 | (n == 0 ? 0x0400 : 0x0008), 0666);
    if (f < 0) return;
    sceKernelWrite(f, t, size_t(p - t)); sceKernelClose(f);
}
