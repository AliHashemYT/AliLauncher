/* PC test for orbis_split.h. The reference below is orbis_copy_ib from the 2.14 driver with its
 * diagnostics and progress markers removed (marks = 0, the default). For random chained streams
 * it checks that the pieces, re-flattened one by one through the same reference, reproduce the
 * whole flattened stream exactly; that no piece is over the limit or over the segment cap; and
 * that no cut lands inside a COND_EXEC window. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "orbis_split.h"

static uint64_t va_base = 0, va_end = UINT64_MAX;

static uint32_t *
ref_copy_ib(uint32_t *dst, const uint32_t *dst_end, const uint32_t *src, uint32_t n, unsigned depth)
{
   uint32_t i = 0;
   while (i < n) {
      const uint32_t hdr = src[i];
      if (hdr == 0)
         return dst;
      if ((hdr & 0xC0000000u) != 0xC0000000u) {
         const uint32_t rest = n - i;
         if (dst + rest > dst_end)
            return NULL;
         memcpy(dst, src + i, (size_t)rest * 4);
         return dst + rest;
      }
      const uint32_t op = (hdr >> 8) & 0xFF;
      const uint32_t cnt = ((hdr >> 16) & 0x3FFF) + 1;
      const uint32_t words = 1 + cnt;
      if (op == 0x10 && i + words > n) {
         ++i;
         continue;
      }
      if (i + words > n) {
         const uint32_t rest = n - i;
         if (dst + rest > dst_end)
            return NULL;
         memcpy(dst, src + i, (size_t)rest * 4);
         return dst + rest;
      }
      if (op == 0x3F && (src[i + 3] & (1u << 20)) != 0) {
         const uint64_t addr = (uint64_t)src[i + 1] | ((uint64_t)(src[i + 2] & 0xFFFFu) << 32);
         const uint32_t size_dw = src[i + 3] & 0xFFFFFu;
         if (depth >= 4096)
            return NULL;
         if (!(size_dw == 0 || addr < va_base || addr + (uint64_t)size_dw * 4 > va_end))
            return ref_copy_ib(dst, dst_end, (const uint32_t *)(uintptr_t)addr, size_dw, depth + 1);
      }
      if (dst + words > dst_end)
         return NULL;
      memcpy(dst, src + i, (size_t)words * 4);
      dst += words;
      i += words;
   }
   return dst;
}

static uint64_t rng = 0x9E3779B97F4A7C15ull;
static uint32_t
rnd(uint32_t m)
{
   rng ^= rng << 13;
   rng ^= rng >> 7;
   rng ^= rng << 17;
   return (uint32_t)(rng % m);
}

#define PKT3(op, cnt) (0xC0000000u | (((cnt) & 0x3FFFu) << 16) | ((op) << 8))

/* Writes random packets into buf (capacity cap), leaving 4 dwords at the end for a chain.
 * Records COND_EXEC windows by value: the payload dword after the header is a marker. */
static uint32_t
fill(uint32_t *buf, uint32_t cap, uint32_t *marker)
{
   uint32_t i = 0;
   while (i + 12 < cap - 4) {
      const uint32_t kind = rnd(20);
      if (kind == 0 && i + 5 + 6 < cap - 4) {
         /* COND_EXEC skipping the next two 3-dword packets */
         buf[i++] = PKT3(0x22, 3);
         buf[i++] = 0x1000;
         buf[i++] = 0;
         buf[i++] = 0;
         buf[i++] = 6;
         for (int k = 0; k < 2; k++) {
            buf[i++] = PKT3(0x76, 1);
            buf[i++] = (*marker)++;
            buf[i++] = 0xC0DE0000u | k;
         }
      } else if (kind == 1) {
         buf[i++] = PKT3(0x10, 0); /* 2-dword NOP */
         buf[i++] = (*marker)++;
      } else {
         const uint32_t body = 1 + rnd(9);
         if (i + 1 + body >= cap - 4)
            break;
         buf[i++] = PKT3(0x76, body - 1);
         for (uint32_t k = 0; k < body; k++)
            buf[i++] = (*marker)++;
      }
   }
   return i;
}

static int
run_case(unsigned ibs, uint32_t ib_dw, uint32_t max_dw, unsigned max_segs, int tail_kind)
{
   uint32_t **ib = calloc(ibs, sizeof(*ib));
   uint32_t *len = calloc(ibs, sizeof(*len));
   uint32_t marker = 1;
   for (unsigned k = 0; k < ibs; k++) {
      ib[k] = calloc(ib_dw + 8, 4);
      len[k] = fill(ib[k], ib_dw, &marker);
   }
   /* chain k -> k+1 with RADV's shape: padding NOP_PAD replaced by chain (sometimes the leftover
    * PKT3_NOP_PAD header sits in front of the chain, as the console showed). */
   for (unsigned k = 0; k + 1 < ibs; k++) {
      uint32_t i = len[k];
      if (rnd(3) == 0)
         ib[k][i++] = PKT3(0x10, 0x3FFF); /* overrunning padding NOP */
      ib[k][i++] = PKT3(0x3F, 2);
      ib[k][i++] = (uint32_t)(uintptr_t)ib[k + 1];
      ib[k][i++] = (uint32_t)((uint64_t)(uintptr_t)ib[k + 1] >> 32);
      ib[k][i++] = (1u << 20) | (1u << 23) | (len[k + 1] + (k + 2 < ibs ? 8 : 0));
      ib[k][i++] = PKT3(0x76, 0); /* dead after the chain */
      ib[k][i++] = 0xDEADDEAD;
      len[k] = i;
   }
   /* the last IB: optional odd tail */
   {
      uint32_t i = len[ibs - 1];
      if (tail_kind == 1) {
         ib[ibs - 1][i++] = 0x80000000u; /* type-2 filler: rest copied as is */
         ib[ibs - 1][i++] = 0;
         ib[ibs - 1][i++] = 0x12345678;
      } else if (tail_kind == 2) {
         ib[ibs - 1][i++] = PKT3(0x76, 20); /* truncated packet */
         ib[ibs - 1][i++] = 1;
      }
      len[ibs - 1] = i;
   }
   /* fix chain sizes now that the lengths are final */
   for (unsigned k = 0; k + 1 < ibs; k++) {
      for (uint32_t i = 0; i < len[k]; i++)
         if (ib[k][i] == PKT3(0x3F, 2) && i + 3 < len[k] && (ib[k][i + 3] & (1u << 20))) {
            ib[k][i + 3] = (1u << 20) | (1u << 23) | len[k + 1];
            break;
         }
   }

   const size_t cap = (size_t)ibs * (ib_dw + 8) + 64;
   uint32_t *ref = calloc(cap, 4);
   uint32_t *ref_end = ref_copy_ib(ref, ref + cap, ib[0], len[0], 0);
   assert(ref_end != NULL);
   const size_t ref_n = (size_t)(ref_end - ref);

   static struct orbis_split_walk w;
   orbis_split_reset(&w);
   if (orbis_split_walk_ib(&w, ib[0], len[0], va_base, va_end) != ORBIS_SPLIT_OK) {
      printf("walk failed\n");
      return 1;
   }
   if (w.total_dw != ref_n) {
      printf("walk total %llu != reference %zu\n", (unsigned long long)w.total_dw, ref_n);
      return 1;
   }

   uint32_t *got = calloc(cap, 4), *g = got;
   struct orbis_split_cursor cur = {0, 0};
   struct orbis_split_run segs[64];
   unsigned pieces = 0;
   for (;;) {
      uint32_t pdw;
      bool stuck;
      const unsigned ns = orbis_split_next_piece(&w, &cur, max_dw, max_segs, segs, &pdw, &stuck);
      if (stuck) {
         printf("stuck\n");
         return 1;
      }
      if (ns == 0)
         break;
      pieces++;
      if (pdw > max_dw || ns > max_segs) {
         printf("piece too big: %u dw, %u segs\n", pdw, ns);
         return 1;
      }
      uint32_t sum = 0;
      uint32_t *piece_start = g;
      for (unsigned s = 0; s < ns; s++) {
         uint32_t *e = ref_copy_ib(g, got + cap, segs[s].p, segs[s].n, 0);
         if (e == NULL || (uint32_t)(e - g) != segs[s].n) {
            printf("segment did not re-flatten verbatim\n");
            return 1;
         }
         if (memcmp(g, segs[s].p, (size_t)segs[s].n * 4) != 0) {
            printf("segment content changed\n");
            return 1;
         }
         g = e;
         sum += segs[s].n;
      }
      if (sum != pdw) {
         printf("piece size mismatch\n");
         return 1;
      }
      /* the cut must not land inside a COND_EXEC window: no piece may start with the
       * 0xC0DE-marked packets that a COND_EXEC in the previous piece covers */
      if (pieces > 1 && piece_start[0] == PKT3(0x76, 1) && (piece_start[2] & 0xFFFF0000u) == 0xC0DE0000u) {
         printf("cut inside a COND_EXEC window\n");
         return 1;
      }
   }
   if ((size_t)(g - got) != ref_n || memcmp(got, ref, ref_n * 4) != 0) {
      printf("concatenated pieces differ from the flattened stream (%zu vs %zu dw)\n",
             (size_t)(g - got), ref_n);
      return 1;
   }
   for (unsigned k = 0; k < ibs; k++)
      free(ib[k]);
   free(ib);
   free(len);
   free(ref);
   free(got);
   return (int)(pieces == 0);
}

int
main(void)
{
   unsigned cases = 0;
   for (int t = 0; t < 400; t++) {
      const unsigned ibs = 1 + rnd(12);
      const uint32_t ib_dw = 64 + rnd(4000);
      const uint32_t max_dw = 16 + rnd(3000);
      const unsigned max_segs = 1 + rnd(16);
      if (run_case(ibs, ib_dw, max_dw, max_segs, rnd(3))) {
         printf("FAILED case %d (ibs %u ib_dw %u max %u segs %u)\n", t, ibs, ib_dw, max_dw, max_segs);
         return 1;
      }
      cases++;
   }
   /* the console's shape: a stream of ~2.5M dwords cut into 393216-dword pieces */
   if (run_case(40, 65536, 393216, 16, 0)) {
      printf("FAILED large case\n");
      return 1;
   }
   cases++;

   /* a cycle must be refused, not looped */
   {
      static uint32_t a[16], b[16];
      a[0] = PKT3(0x10, 0);
      a[2] = PKT3(0x3F, 2);
      a[3] = (uint32_t)(uintptr_t)b;
      a[4] = (uint32_t)((uint64_t)(uintptr_t)b >> 32);
      a[5] = (1u << 20) | 6;
      b[0] = PKT3(0x10, 0);
      b[2] = PKT3(0x3F, 2);
      b[3] = (uint32_t)(uintptr_t)a;
      b[4] = (uint32_t)((uint64_t)(uintptr_t)a >> 32);
      b[5] = (1u << 20) | 6;
      static struct orbis_split_walk w;
      orbis_split_reset(&w);
      if (orbis_split_walk_ib(&w, a, 6, va_base, va_end) != ORBIS_SPLIT_CYCLE) {
         printf("FAILED: cycle not detected\n");
         return 1;
      }
      cases++;
   }
   printf("orbis_split: %u cases passed\n", cases);
   return 0;
}
