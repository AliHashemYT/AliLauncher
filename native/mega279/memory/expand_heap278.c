/* AliLauncher by AliHashemYT. 2.78, 26.x only: the heap for small requests grows by at most 32 MiB at a time. The C library doubles the step
 * without an end; in 2.77 it took 512 MiB at once and left 538 MiB for the graphics of a shader pack (native-memory.log). */
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>
void *__mmap(void *, size_t, int, int, int, off_t);
void *__expand_heap(size_t *size) { /* called with the lock of malloc held */
    static unsigned mmap_step; size_t n = *size;
    if (n >= 0x7fffffffffffc000u) { errno = ENOMEM; return 0; }
    n = (n + 0x3fff) & ~(size_t)0x3fff; const size_t least = (size_t)0x4000 << (mmap_step / 2); if (n < least) n = least;
    void *p = __mmap(0, n, 3, 0x1002, -1, 0); if (p == (void *)-1) return 0;
    if (mmap_step < 22) mmap_step++;
    *size = n; return p;
}
