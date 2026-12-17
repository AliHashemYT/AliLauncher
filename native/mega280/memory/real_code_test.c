/* AliLauncher by AliHashemYT. The malloc and realloc of a finished PS4 program, its own machine code, run on the PC.
 * The program is laid out as on the PS4; only __mmap, __munmap, __madvise and __errno_location lead to this file.
 * usage: real_code_test <program.elf> <addresses, from real_code_test.py> */
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define SYSV __attribute__((sysv_abi))
static char *base, *area; static size_t used; static int err;
static size_t lens[4096]; static char *addrs[4096]; static int maps;
/* Every mapping follows the one before, as in the blocks of orbis_mmap. */
static SYSV void *my_mmap(void *a, size_t n, int p, int f, int fd, long long o) { n = (n + 0x3fff) & ~(size_t)0x3fff; if (used + n > (900ull << 20)) return (void *)-1; char *r = area + used; used += n; addrs[maps] = r; lens[maps++] = n; return r; }
static SYSV int my_munmap(void *a, size_t n) { return 0; }
static SYSV int my_madvise(void *a, size_t n, int x) { return 0; }
static SYSV int *my_errno(void) { return &err; }
static void lead(uint64_t at, void *to) { unsigned char c[12] = {0x48, 0xb8}; memcpy(c + 2, &to, 8); c[10] = 0xff; c[11] = 0xe0; memcpy(base + at, c, 12); }
typedef SYSV void *(*malloc_t)(size_t); typedef SYSV void *(*realloc_t)(void *, size_t);
static LONG WINAPI fault(EXCEPTION_POINTERS *e) { printf("FAULT %lx at program %llx, address %llx\n", e->ExceptionRecord->ExceptionCode, (unsigned long long)((char *)e->ExceptionRecord->ExceptionAddress - base), (unsigned long long)e->ExceptionRecord->ExceptionInformation[1]); fflush(stdout); CONTEXT *c = e->ContextRecord; printf("kind %llu rsp %llx rip %llx base %p\n", (unsigned long long)e->ExceptionRecord->ExceptionInformation[0], c->Rsp, c->Rip, base); fflush(stdout); ExitProcess(3); }
int main(int argc, char **argv) {
    AddVectoredExceptionHandler(1, fault); FILE *f = fopen(argv[1], "rb"); uint64_t at[6]; for (int i = 0; i < 6; i++) at[i] = strtoull(argv[2 + i], 0, 16);
    unsigned char h[64]; fread(h, 1, 64, f); uint64_t ph = *(uint64_t *)(h + 32); int n = *(uint16_t *)(h + 56);
    base = VirtualAlloc(0, 0x8000000, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE); area = VirtualAlloc(0, 1000ull << 20, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE); if (!base || !area) return 2;
    for (int i = 0; i < n; i++) { uint64_t p[7]; _fseeki64(f, ph + 56 * i, 0); fread(p, 1, 56, f); uint32_t t = (uint32_t)p[0]; if (t != 1 && t != 0x61000010) continue; if (p[2] + p[4] > 0x8000000) return 2; _fseeki64(f, p[1], 0); if (fread(base + p[2], 1, p[4], f) != p[4]) return 2; }
    lead(at[2], my_mmap); lead(at[3], my_munmap); lead(at[4], my_madvise); lead(at[5], my_errno);
    malloc_t m = (malloc_t)(base + at[0]); realloc_t r = (realloc_t)(base + at[1]); int bad = 0;
    /* What radv_pipeline_retain_shaders does with a saved shader: a buffer of 512 KiB becomes as small as its content. */
    for (size_t small = 20000; small < 520000; small += 25000) {
        char *blob = m(524288); memset(blob, 0x11, 524288);
        char *warm = m(small); (void)warm;
        int first = maps; char *now = r(blob, small); size_t end = 0;
        /* Everything after the new buffer belongs to others; it was zero or other data before. */
        if (now != blob) { char *e = now + ((small + 0x4000) & ~(size_t)0x3fff); for (size_t i = 0; e + i < area + used + 600000 && i < 600000; i++) if (e[i] == 0x11) end = i + 1; }
        for (size_t i = 0; i < small; i++) if (now[i] != 0x11) { printf("content lost\n"); return 1; }
        if (end) { bad++; if (bad <= 4) printf("shrink 524288 -> %zu: wrote %zu bytes past the new buffer\n", small, end); } (void)first;
        memset(area + used, 0, 700000); area[0] = area[0];
    }
    printf("%s: %d of 20 shrinks wrote into memory of others\n", bad ? "BROKEN" : "GOOD", bad); return bad != 0;
}
