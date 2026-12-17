/* AliLauncher by AliHashemYT. PC test of 2.77: does with saved shaders what the PS4 driver does when a fragment or vertex
 * library is made: SPIR-V to NIR, then the NIR is saved (nir_serialize), read back and saved again.
 * usage: compile_shaders <file.spv>...   one process per file, so that a crash names its shader
 *        THREADS=n compile_shaders <files>  n threads compile them all at the same time, ROUNDS times, as Iris does */
#include <windows.h>
#include <psapi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "nir/nir.h"
#include "nir/nir_serialize.h"
#include "radv_shader.h"
#include "tools/radv_debug_nir.h"
#include "radv_pipeline_graphics.h"
#include "ac_gpu_info.h"
#include "util/ralloc.h"
#include "vk_debug_report.h"
#include "radv_descriptor_set.h"

/* FAIL_AT=n FAIL_SIZE=b: from the n-th request of at least b bytes on, FAIL_COUNT requests of that size fail, as on a PS4 without memory. */
static long fail_at = -1, fail_size = 200000, fail_count = 1, big;
void *__real_malloc(size_t n);
void *
__wrap_malloc(size_t n)
{
   if (fail_at >= 0 && n >= (size_t)fail_size) {
      long k = big++;
      if (k >= fail_at && k < fail_at + fail_count) return NULL;
   }
   return __real_malloc(n);
}

static struct radv_compiler_info info;
static struct ac_compiler_info ac;

static void
setup(void)
{
   ac.gfx_level = GFX7;
   ac.num_simd_per_compute_unit = 4;
   ac.max_waves_per_simd = 10;
   ac.num_physical_sgprs_per_simd = 512;
   ac.min_sgpr_alloc = 8;
   ac.max_sgpr_alloc = 104;
   ac.sgpr_alloc_granularity = 8;
   ac.num_physical_wave64_vgprs_per_simd = 256;
   ac.min_wave64_vgpr_alloc = 4;
   ac.max_vgpr_alloc = 256;
   ac.wave64_vgpr_alloc_granularity = 4;
   ac.lds_size_per_workgroup = 32768;
   ac.has_fmask = true;
   info.ac = &ac;
   info.key.use_fmask = true;
   info.key.ge_wave_size = info.key.ps_wave_size = info.key.cs_wave_size = info.key.rt_wave_size = 64;
   info.subgroup_size = info.min_subgroup_size = info.max_subgroup_size = 64;
   info.cache_disabled = true;
   static struct spirv_capabilities caps;
   memset(&caps, 1, sizeof(caps));
   info.spirv_caps = caps;
   static struct radv_debug_nir debug_nir;
   info.debug.debug_nir = &debug_nir;
   static struct vk_debug_report report;
   list_inithead(&report.callbacks);
   info.debug.debug_report = &report;
   radv_get_nir_options(&info);
}

static int
all(int argc, char **argv, int first)
{
   for (int j = 1; j < argc; j++) {
      int i = 1 + (j - 1 + first) % (argc - 1);
      FILE *f = fopen(argv[i], "rb");
      if (!f) return 2;
      fseek(f, 0, SEEK_END);
      long n = ftell(f);
      rewind(f);
      uint32_t *code = malloc(n);
      if (fread(code, 1, n, f) != (size_t)n) return 2;
      fclose(f);
      int model = -1;
      char name[64] = "main";
      for (long w = 5; w < n / 4; w += code[w] >> 16) {
         if ((code[w] & 0xffff) == 15) { model = code[w + 1]; snprintf(name, sizeof(name), "%s", (char *)&code[w + 3]); break; }
         if (!(code[w] >> 16)) return 2;
      }
      static const mesa_shader_stage stages[] = {MESA_SHADER_VERTEX, MESA_SHADER_TESS_CTRL, MESA_SHADER_TESS_EVAL, MESA_SHADER_GEOMETRY, MESA_SHADER_FRAGMENT, MESA_SHADER_COMPUTE};
      if (model < 0 || model > 5) { continue; }
      struct radv_shader_stage stage = {.stage = stages[model], .next_stage = MESA_SHADER_NONE, .entrypoint = name};
      stage.spirv.data = (const char *)code;
      stage.spirv.size = n;
      for (int s = 0; s < MAX_SETS; s++) stage.layout.set[s].layout = calloc(1, 1 << 18); /* empty bindings: no fixed samplers */
      stage.layout.num_sets = MAX_SETS;
      struct radv_spirv_to_nir_options options = {.lower_view_index_to_zero = true};
      printf("%s stage %d", argv[i], model); fflush(stdout);
      nir_shader *nir = radv_shader_spirv_to_nir(&info, &stage, &options, false);
      printf(" nir"); fflush(stdout);
      if (getenv("PRINT_NIR")) nir_print_shader(nir, stdout);
#ifndef NDEBUG
      nir_validate_shader(nir, "before saving");
      printf(" valid"); fflush(stdout);
#endif
      struct blob a, b;
      blob_init(&a);
      nir_serialize(&a, nir, true);
      printf(" saved %u", (unsigned)a.size); fflush(stdout);
      struct blob_reader r;
      blob_reader_init(&r, a.data, a.size);
      nir_shader *again = nir_deserialize(NULL, nir->options, &r);
      blob_init(&b);
      nir_serialize(&b, again, true);
      printf(" %s\n", a.size == b.size && !memcmp(a.data, b.data, a.size) ? "ok" : "ok-differs"); fflush(stdout);
      if (fail_at >= 0) printf("big requests %ld\n", big);
      ralloc_free(nir);
      ralloc_free(again);
      free(code);
   }
   return 0;
}

static LONG WINAPI
fault(EXCEPTION_POINTERS *e)
{
   printf("\nFAULT address 0x%llx at 0x%llx\n", (unsigned long long)e->ExceptionRecord->ExceptionInformation[1],
          (unsigned long long)((char *)e->ExceptionRecord->ExceptionAddress - (char *)GetModuleHandleA(NULL)) + 0x140000000ull);
   fflush(stdout);
   ExitProcess(3);
}

static int count;
static char **names;

static DWORD WINAPI
worker(void *arg)
{
   for (int r = 0; r < atoi(getenv("ROUNDS") ? getenv("ROUNDS") : "1"); r++)
      all(count, names, (int)(intptr_t)arg * 7 + r);
   return 0;
}

int
main(int argc, char **argv)
{
   SetUnhandledExceptionFilter(fault);
   setup();
   glsl_type_singleton_init_or_ref();
   if (getenv("FAIL_SIZE")) fail_size = atol(getenv("FAIL_SIZE"));
   if (getenv("FAIL_COUNT")) fail_count = atol(getenv("FAIL_COUNT"));
   if (getenv("FAIL_AT")) fail_at = atol(getenv("FAIL_AT"));
   if (!getenv("THREADS")) {
      int code = all(argc, argv, 0);
      PROCESS_MEMORY_COUNTERS m = {.cb = sizeof(m)};
      GetProcessMemoryInfo(GetCurrentProcess(), &m, sizeof(m));
      if (getenv("SHOW_MEMORY")) printf("PEAK %llu KiB\n", (unsigned long long)m.PeakPagefileUsage / 1024);
      return code;
   }
   HANDLE h[64];
   int n = atoi(getenv("THREADS"));
   count = argc;
   names = argv;
   for (int i = 0; i < n; i++) h[i] = CreateThread(NULL, 16 << 20, worker, (void *)(intptr_t)i, 0, NULL);
   for (int i = 0; i < n; i++) WaitForSingleObject(h[i], INFINITE);
   printf("ALL THREADS DONE\n");
   return 0;
}
