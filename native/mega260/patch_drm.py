"""Derive the 2.60 driver source from the frozen 2.14 source (native/launcher-v214/ac_orbis_drm.c).

Every edit is an exact, single-occurrence replacement, checked here. The output is written to
native/mega260/ac_orbis_drm.c. See orbis_split.h for the reason.
"""
from pathlib import Path
import hashlib
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'native/launcher-v214/ac_orbis_drm.c'
EXPECTED_SHA = 'e7fd12647c9ce2a48ab908ac38d7cfe8f64bab849ed2fa1975e4ddb39e16fe3d'

WRAPPER = r'''
/* ⚠ AliLauncher 2.60: A SUBMISSION LARGER THAN ONE STAGING SLOT IS SPLIT, NOT REFUSED.
 *
 * 2.58 on the console: Minecraft 26.3 passed its loading screen and then every frame was refused with
 * "submission does not fit the 524288 dword staging buffer". RADV turns a refused submission into a lost
 * device, and the game stopped in vkQueuePresentKHR with VK_ERROR_DEVICE_LOST.
 *
 * orbis_submit_one is the unchanged 2.14 path; the only change inside it is that this one refusal now
 * returns -E2BIG instead of -ENOMEM, so it can be told apart. When it does, the stream is walked by
 * orbis_split.h with the flattener's own rules and cut at packet boundaries into pieces of at most 3/4 of a
 * slot. Each piece goes back through orbis_submit_one as plain IB chunks that point into RADV's memory,
 * so each still becomes ONE flat command buffer with its own end-of-pipe fence - the shape that is proven
 * here. Wait-syncobjs go with the first piece, signal-syncobjs and the returned sequence number with the
 * last, so RADV's fence covers every piece.
 *
 * The whole-submission lock keeps another thread's submission from landing between two pieces. */
static simple_mtx_t orbis_whole_submit_lock = SIMPLE_MTX_INITIALIZER;
static struct orbis_split_walk orbis_split_state;

#define ORBIS_SPLIT_PIECE_DW (ORBIS_FENCE_CB_BYTES / 4 / 4 * 3)
#define ORBIS_SPLIT_MAX_CHUNKS 64

static int
orbis_submit_split(ac_drm_device *dev, uint32_t ctx_id, uint32_t bo_list_handle, int num_chunks,
                   struct drm_amdgpu_cs_chunk *chunks, uint64_t *seq_no)
{
   static unsigned said;
   struct orbis_split_walk *const w = &orbis_split_state;
   unsigned n_ib = 0;

   if (num_chunks <= 0 || num_chunks > ORBIS_SPLIT_MAX_CHUNKS - ORBIS_MAX_IBS_PER_SUBMIT) {
      mesa_loge("orbis-drm: split: %d chunks is more than this path takes - refusing", num_chunks);
      return -ENOMEM;
   }

   orbis_split_reset(w);
   for (int i = 0; i < num_chunks; i++) {
      if (chunks[i].chunk_id != AMDGPU_CHUNK_ID_IB)
         continue;
      const struct drm_amdgpu_cs_chunk_ib *ib = (const void *)(uintptr_t)chunks[i].chunk_data;
      const enum orbis_split_status st = orbis_split_walk_ib(
         w, (const uint32_t *)(uintptr_t)ib->va_start, ib->ib_bytes / 4, orbis_va_base, orbis_va_end);
      ++n_ib;
      if (st != ORBIS_SPLIT_OK) {
         mesa_loge("orbis-drm: split: the walk of IB chunk %u stopped (%s) after %u run(s), %" PRIu64
                   " dwords and %u chain(s) - refusing",
                   n_ib - 1,
                   st == ORBIS_SPLIT_CYCLE         ? "a chain leads back to an IB already walked"
                   : st == ORBIS_SPLIT_CHAIN_DEPTH ? "the chain is deeper than the flattener allows"
                                                    : "more runs than the walk can hold",
                   w->n_runs, w->total_dw, w->chains);
         return -ENOMEM;
      }
   }

   struct drm_amdgpu_cs_chunk ck[ORBIS_SPLIT_MAX_CHUNKS];
   struct drm_amdgpu_cs_chunk_ib ibs[ORBIS_MAX_IBS_PER_SUBMIT];
   struct orbis_split_run segs[ORBIS_MAX_IBS_PER_SUBMIT];
   struct orbis_split_cursor cur = {0, 0};
   unsigned pieces = 0;
   uint64_t last_seq = 0;

   for (;;) {
      uint32_t piece_dw = 0;
      bool stuck = false;
      const unsigned ns = orbis_split_next_piece(w, &cur, ORBIS_SPLIT_PIECE_DW, ORBIS_MAX_IBS_PER_SUBMIT,
                                                 segs, &piece_dw, &stuck);
      if (stuck) {
         mesa_loge("orbis-drm: split: one unit after piece %u is larger than %u dwords - refusing the rest",
                   pieces, (unsigned)ORBIS_SPLIT_PIECE_DW);
         return pieces ? -EIO : -ENOMEM;
      }
      if (ns == 0)
         break;

      const bool first = pieces == 0;
      const bool last = cur.run >= w->n_runs;
      int n = 0;

      for (int i = 0; i < num_chunks; i++) {
         const uint32_t id = chunks[i].chunk_id;
         if (id == AMDGPU_CHUNK_ID_IB)
            continue;
         if (id == AMDGPU_CHUNK_ID_SYNCOBJ_IN && !first)
            continue;
         if (id != AMDGPU_CHUNK_ID_SYNCOBJ_IN && !last)
            continue;
         ck[n++] = chunks[i];
      }
      for (unsigned s = 0; s < ns; s++) {
         memset(&ibs[s], 0, sizeof(ibs[s]));
         ibs[s].va_start = (uint64_t)(uintptr_t)segs[s].p;
         ibs[s].ib_bytes = segs[s].n * 4;
         ibs[s].ip_type = AMDGPU_HW_IP_GFX;
         ck[n].chunk_id = AMDGPU_CHUNK_ID_IB;
         ck[n].length_dw = sizeof(ibs[s]) / 4;
         ck[n].chunk_data = (uint64_t)(uintptr_t)&ibs[s];
         ++n;
      }

      uint64_t piece_seq = 0;
      const int r = orbis_submit_one(dev, ctx_id, bo_list_handle, n, ck, &piece_seq);
      if (r != 0) {
         mesa_loge("orbis-drm: split: piece %u (%u dwords in %u segment(s)) failed with %d", pieces, piece_dw,
                   ns, r);
         return pieces ? -EIO : r;
      }
      last_seq = piece_seq;
      ++pieces;
   }

   if (orbis_budget(&said, 8))
      mesa_logi("orbis-drm: split: %" PRIu64 " dwords in %u IB chunk(s), %u chain(s) and %u run(s) went to the GPU "
                "as %u piece(s) of at most %u dwords, ending at submission #%" PRIu64,
                w->total_dw, n_ib, w->chains, w->n_runs, pieces, (unsigned)ORBIS_SPLIT_PIECE_DW, last_seq);
   *seq_no = last_seq;
   return 0;
}

int
ac_drm_cs_submit_raw2(ac_drm_device *dev, uint32_t ctx_id, uint32_t bo_list_handle, int num_chunks,
                      struct drm_amdgpu_cs_chunk *chunks, uint64_t *seq_no)
{
   simple_mtx_lock(&orbis_whole_submit_lock);
   int r = orbis_submit_one(dev, ctx_id, bo_list_handle, num_chunks, chunks, seq_no);
   if (r == -E2BIG) {
      orbis_in_split = true;
      r = orbis_submit_split(dev, ctx_id, bo_list_handle, num_chunks, chunks, seq_no);
      orbis_in_split = false;
   }
   simple_mtx_unlock(&orbis_whole_submit_lock);
   return r;
}
'''

EDITS = [
    ('#include "gpu_demand_memory.h"\n',
     '#include "gpu_demand_memory.h"\n#include "orbis_split.h" /* AliLauncher 2.60 */\n'
     '/* AliLauncher 2.60: true while the pieces of one split submission go out. Pieces are sent back to back, so\n'
     ' * the hang detector, which counts submissions with an unchanged fence label, must not read them as a stall. */\n'
     'static bool orbis_in_split;\n'),
    ('   if (orbis_dump_hung_enabled() && queued > 2) {\n',
     '   if (orbis_dump_hung_enabled() && queued > 2 && !orbis_in_split) {\n'),
    ('int\nac_drm_cs_submit_raw2(ac_drm_device *dev, uint32_t ctx_id, uint32_t bo_list_handle, int num_chunks,\n'
     '                      struct drm_amdgpu_cs_chunk *chunks, uint64_t *seq_no)\n{\n   /* End to end',
     'static int\norbis_submit_one(ac_drm_device *dev, uint32_t ctx_id, uint32_t bo_list_handle, int num_chunks,\n'
     '                 struct drm_amdgpu_cs_chunk *chunks, uint64_t *seq_no)\n{\n   /* End to end'),
    ('         --orbis_submit_seq_no;\n         simple_mtx_unlock(&orbis_submit_lock);\n'
     '         { return orbis_submit_return(-ENOMEM, orbis_submit_t0); }\n      }\n\n      /* ⚠ TRUNCATION',
     '         --orbis_submit_seq_no;\n         simple_mtx_unlock(&orbis_submit_lock);\n'
     '         /* AliLauncher 2.60: -E2BIG marks "too large for one slot", which ac_drm_cs_submit_raw2 splits. */\n'
     '         { return orbis_submit_return(-E2BIG, orbis_submit_t0); }\n      }\n\n      /* ⚠ TRUNCATION'),
    ('         mesa_loge("orbis-drm: submission does not fit the %u dword staging buffer - chunk %u of %u, %u dwords "\n',
     '         static unsigned said_fit; /* AliLauncher 2.60: the split path reports each one */\n'
     '         if (orbis_budget(&said_fit, 4))\n'
     '         mesa_loge("orbis-drm: submission does not fit the %u dword staging buffer - chunk %u of %u, %u dwords "\n'),
    ('#undef ORBIS_SUBMIT_STAGE\n}\n', '#undef ORBIS_SUBMIT_STAGE\n}\n' + WRAPPER),
]


def main():
    data = SOURCE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == EXPECTED_SHA, 'frozen 2.14 source changed'
    text = data.decode('utf-8')
    for old, new in EDITS:
        # The frozen source mixes CRLF and LF, so each edit matches either and keeps what it found.
        pattern = re.compile('\r?\n'.join(re.escape(part) for part in old.split('\n')))
        found = pattern.findall(text)
        assert len(found) == 1, (len(found), old[:80])
        eol = '\r\n' if '\r\n' in found[0] else '\n'
        text = pattern.sub(lambda m: new.replace('\n', eol), text, count=1)
    out = HERE / 'ac_orbis_drm.c'
    out.write_bytes(text.encode('utf-8'))
    print(out, hashlib.sha256(text.encode('utf-8')).hexdigest())


if __name__ == '__main__':
    main()
