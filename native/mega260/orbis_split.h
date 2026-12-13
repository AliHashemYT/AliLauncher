/* AliLauncher 2.60: split a RADV submission that is too large for one staging slot.
 *
 * Evidence (2.58 on PS4, Minecraft 26.3): after the red Mojang loading screen the driver logged
 *   "submission does not fit the 524288 dword staging buffer - chunk 1 of 3"
 * for every frame, RADV saw the refusal as a lost device, and the game ended with
 * VK_ERROR_DEVICE_LOST in vkQueuePresentKHR.
 *
 * The driver copies (flattens) every submission into one 2 MiB slot, because a single flat
 * command buffer per sceGnmSubmitCommandBuffers call is the only shape proven on this console.
 * This file keeps that shape. It walks RADV's command stream exactly as orbis_copy_ib does
 * (same packet rules, same chain following), records the packet ranges as pointers into RADV's
 * own IB memory, and then cuts them into pieces at packet boundaries. Each piece is submitted on
 * its own, in order, through the unchanged single-slot path. Registers persist between
 * submissions on the one graphics ring, the same as at RADV's own IB-chain boundaries, which
 * RADV places between any two packets. The one packet whose meaning spans the following dwords,
 * COND_EXEC, is never cut inside.
 *
 * No large buffer is allocated: the walk stores pointers only.
 *
 * Pure C with no Mesa dependencies, so the PC test can include it unchanged. */
#ifndef ORBIS_SPLIT_H
#define ORBIS_SPLIT_H

#include <stdbool.h>
#include <stdint.h>

#define ORBIS_SPLIT_MAX_RUNS 16384
#define ORBIS_SPLIT_MAX_CHAINS 16384
#define ORBIS_SPLIT_MAX_DEPTH 4096 /* the same bound as ORBIS_CHAIN_MAX_DEPTH */

struct orbis_split_run {
   const uint32_t *p;
   uint32_t n;
   /* From this offset to n the run is copied as one unit, as orbis_copy_ib copies it
    * (a non-type-3 header or a truncated packet: "copy the rest"). n when there is none. */
   uint32_t opaque_at;
};

enum orbis_split_status {
   ORBIS_SPLIT_OK = 0,
   ORBIS_SPLIT_TOO_MANY_RUNS,
   ORBIS_SPLIT_CHAIN_DEPTH,
   ORBIS_SPLIT_CYCLE,
};

struct orbis_split_walk {
   struct orbis_split_run runs[ORBIS_SPLIT_MAX_RUNS];
   uint32_t n_runs;
   uint64_t total_dw;
   uint32_t chains;
   uint64_t visited[ORBIS_SPLIT_MAX_CHAINS];
};

struct orbis_split_cursor {
   uint32_t run;
   uint32_t off;
};

static inline void
orbis_split_reset(struct orbis_split_walk *w)
{
   w->n_runs = 0;
   w->total_dw = 0;
   w->chains = 0;
}

static inline bool
orbis_split_push(struct orbis_split_walk *w, const uint32_t *p, uint32_t n, uint32_t opaque_at)
{
   if (n == 0)
      return true;
   if (w->n_runs >= ORBIS_SPLIT_MAX_RUNS)
      return false;
   w->runs[w->n_runs].p = p;
   w->runs[w->n_runs].n = n;
   w->runs[w->n_runs].opaque_at = opaque_at < n ? opaque_at : n;
   w->n_runs++;
   w->total_dw += n;
   return true;
}

/* Walks one IB chunk and every chain it leads to. The rules mirror orbis_copy_ib line for line:
 * a zero header ends the IB, a non-type-3 header or a truncated packet makes the rest one unit, a
 * padding NOP whose count overruns the IB loses its header and the walk continues, and a CHAIN
 * whose target lies inside [va_base, va_end) replaces the rest of the IB. A chain outside the
 * window stays in the stream, as the flattener leaves it. */
static inline enum orbis_split_status
orbis_split_walk_ib(struct orbis_split_walk *w, const uint32_t *src, uint32_t n, uint64_t va_base,
                    uint64_t va_end)
{
   unsigned depth = 0;

   for (;;) {
      uint32_t i = 0, run_start = 0, opaque_at = UINT32_MAX;
      const uint32_t *next = NULL;
      uint32_t next_n = 0;
      uint64_t next_va = 0;

      while (i < n) {
         const uint32_t hdr = src[i];
         if (hdr == 0)
            break;
         if ((hdr & 0xC0000000u) != 0xC0000000u) {
            opaque_at = i;
            i = n;
            break;
         }
         const uint32_t op = (hdr >> 8) & 0xFFu;
         const uint32_t words = 2 + ((hdr >> 16) & 0x3FFFu);

         if (op == 0x10 /* IT_NOP */ && i + words > n) {
            if (!orbis_split_push(w, src + run_start, i - run_start, UINT32_MAX))
               return ORBIS_SPLIT_TOO_MANY_RUNS;
            ++i;
            run_start = i;
            continue;
         }
         if (i + words > n) {
            opaque_at = i;
            i = n;
            break;
         }
         if (op == 0x3F /* IT_INDIRECT_BUFFER */ && (src[i + 3] & (1u << 20)) != 0) {
            const uint64_t addr = (uint64_t)src[i + 1] | ((uint64_t)(src[i + 2] & 0xFFFFu) << 32);
            const uint32_t size_dw = src[i + 3] & 0xFFFFFu;
            if (size_dw != 0 && addr >= va_base && addr + (uint64_t)size_dw * 4 <= va_end) {
               next = (const uint32_t *)(uintptr_t)addr;
               next_n = size_dw;
               next_va = addr;
               break;
            }
         }
         i += words;
      }

      if (!orbis_split_push(w, src + run_start, i - run_start,
                            opaque_at == UINT32_MAX ? UINT32_MAX : opaque_at - run_start))
         return ORBIS_SPLIT_TOO_MANY_RUNS;
      if (next == NULL)
         return ORBIS_SPLIT_OK;
      if (++depth >= ORBIS_SPLIT_MAX_DEPTH)
         return ORBIS_SPLIT_CHAIN_DEPTH;
      for (uint32_t k = 0; k < w->chains; k++)
         if (w->visited[k] == next_va)
            return ORBIS_SPLIT_CYCLE;
      if (w->chains >= ORBIS_SPLIT_MAX_CHAINS)
         return ORBIS_SPLIT_CHAIN_DEPTH;
      w->visited[w->chains++] = next_va;
      src = next;
      n = next_n;
   }
}

/* Cuts the next piece starting at *cur: at most max_dw dwords and max_segs segments, ending on a
 * packet boundary that is not inside a COND_EXEC window. Returns the segment count, 0 when the
 * walk is finished. *stuck is set when the next unit alone is larger than max_dw. */
static inline unsigned
orbis_split_next_piece(const struct orbis_split_walk *w, struct orbis_split_cursor *cur,
                       uint32_t max_dw, unsigned max_segs, struct orbis_split_run *segs,
                       uint32_t *piece_dw, bool *stuck)
{
   *stuck = false;
   *piece_dw = 0;
   if (cur->run >= w->n_runs || max_segs == 0)
      return 0;

   struct orbis_split_cursor c = *cur, best = *cur;
   bool have_best = false;
   uint32_t total = 0, best_total = 0, protect = 0;
   unsigned segs_used = 1;

   for (;;) {
      if (c.run >= w->n_runs) {
         best = c;
         best_total = total;
         have_best = true;
         break;
      }
      const struct orbis_split_run *r = &w->runs[c.run];
      if (c.off >= r->n) {
         c.run++;
         c.off = 0;
         if (c.run < w->n_runs) {
            if (protect == 0 && total > 0) {
               best = c;
               best_total = total;
               have_best = true;
            }
            if (segs_used + 1 > max_segs)
               break;
            segs_used++;
         }
         continue;
      }
      if (protect == 0 && total > 0) {
         best = c;
         best_total = total;
         have_best = true;
      }

      uint32_t words = 1, skip = 0;
      bool cond = false;
      if (c.off >= r->opaque_at) {
         words = r->n - c.off;
      } else {
         const uint32_t hdr = r->p[c.off];
         if ((hdr >> 30) == 3) {
            words = 2 + ((hdr >> 16) & 0x3FFFu);
            if (c.off + words > r->n)
               words = r->n - c.off;
            else if (((hdr >> 8) & 0xFFu) == 0x22 /* IT_COND_EXEC */ && words >= 2) {
               skip = r->p[c.off + words - 1] & 0x3FFFu;
               cond = true;
            }
         }
      }
      if ((uint64_t)total + words > max_dw)
         break;
      total += words;
      c.off += words;
      protect = protect > words ? protect - words : 0;
      if (cond && skip > protect)
         protect = skip;
   }

   if (!have_best || best_total == 0) {
      *stuck = true;
      return 0;
   }

   unsigned k = 0;
   struct orbis_split_cursor s = *cur;
   while (s.run < best.run || (s.run == best.run && s.off < best.off)) {
      const struct orbis_split_run *r = &w->runs[s.run];
      const uint32_t end = s.run == best.run ? best.off : r->n;
      if (end > s.off) {
         segs[k].p = r->p + s.off;
         segs[k].n = end - s.off;
         segs[k].opaque_at = r->opaque_at > s.off ? r->opaque_at - s.off : 0;
         if (segs[k].opaque_at > segs[k].n)
            segs[k].opaque_at = segs[k].n;
         k++;
      }
      s.run++;
      s.off = 0;
   }
   *cur = best;
   *piece_dw = best_total;
   return k;
}

#endif
