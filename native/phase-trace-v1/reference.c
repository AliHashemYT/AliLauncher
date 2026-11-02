#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>
#include "phase_trace.c"

static unsigned checks;
static void check(int value) { if (!value) { fputs("Phase reference assertion\n", stderr); exit(2); } ++checks; }
static int expected(uint64_t n) { return n <= 4 || (n & (n - 1)) == 0; }
static DWORD WINAPI concurrent(LPVOID ignored) {
    (void)ignored;
    unsigned kept = 0;
    for (unsigned i = 0; i < 10000; ++i) {
        kept += ps4java_phase_trace_keep("Zero VM phase 980");
        if (!ps4java_phase_trace_keep("Java TLS checkpoint 15")) return UINT32_MAX;
    }
    return kept;
}
int main(int argc, char **argv) {
    if (argc == 3 && strcmp(argv[1], "replay") == 0) {
        FILE *input = fopen(argv[2], "rb"); check(input != NULL);
        char line[512]; unsigned total = 0, kept = 0;
        while (fgets(line, sizeof(line), input)) {
            size_t n = strlen(line); check(n > 0 && line[n - 1] == '\n');
            line[--n] = 0; if (n && line[n - 1] == '\r') line[--n] = 0;
            ++total;
            if (ps4java_phase_trace_keep(line)) { puts(line); ++kept; }
        }
        check(!ferror(input)); check(fclose(input) == 0);
        fprintf(stderr, "REPLAY_TOTAL %u KEPT %u\n", total, kept); return 0;
    }
    if (argc == 2 && strcmp(argv[1], "concurrent") == 0) {
        HANDLE workers[8];
        for (unsigned i = 0; i < 8; ++i) { workers[i] = CreateThread(NULL, 0, concurrent, NULL, 0, NULL); check(workers[i] != NULL); }
        check(WaitForMultipleObjects(8, workers, TRUE, 10000) == WAIT_OBJECT_0);
        unsigned total = 0;
        for (unsigned i = 0; i < 8; ++i) { DWORD result; check(GetExitCodeThread(workers[i], &result)); check(result != UINT32_MAX); total += result; check(CloseHandle(workers[i])); }
        unsigned want = 0; for (unsigned i = 1; i <= 80000; ++i) want += expected(i);
        check(phase_trace_counts[980] == 80000 && total == want);
        printf("CONCURRENT_CALLS 80000 KEPT %u CHECKS %u\n", total, checks); return 0;
    }
    check(argc == 2 && strcmp(argv[1], "edges") == 0);
    const char *visible[] = {"Java TLS checkpoint 1", "Zero runtime gate 1", "Minecraft entry Main invoke", "Zero DestroyJavaVM begin", "Zero VM phase", "Zero VM phase -1", "Zero VM phase 01", "Zero VM phase 4096", "Zero VM phase 999999999999999999999", "Zero VM phase 1 trailing", "Zero VM phase +1", "Zero VM phase ", "", NULL};
    for (unsigned i = 0; i < sizeof(visible) / sizeof(visible[0]); ++i)
        for (unsigned n = 0; n < 16; ++n) check(ps4java_phase_trace_keep(visible[i]) == 1);
    for (unsigned i = 1; i <= 1000000; ++i) check(ps4java_phase_trace_keep("Zero VM phase 980") == expected(i));
    for (unsigned i = 1; i <= 1000; ++i) check(ps4java_phase_trace_keep("Zero VM phase 4095") == expected(i));
    phase_trace_counts[12] = UINT64_MAX - 1;
    check(ps4java_phase_trace_keep("Zero VM phase 12") == 0);
    check(phase_trace_counts[12] == UINT64_MAX);
    check(ps4java_phase_trace_keep("Zero VM phase 12") == 1);
    check(phase_trace_counts[12] == UINT64_MAX);
    printf("EDGE_CHECKS %u\n", checks); return 0;
}
