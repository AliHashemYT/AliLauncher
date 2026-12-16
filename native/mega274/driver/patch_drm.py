"""Derive the 2.74 driver sources from the frozen ones (2.60 for the Vulkan games, 2.14 for the OpenGL games): the flattener reads command lists through a streaming copy.
See orbis_stream_copy.h for the reason"""
from pathlib import Path
NATIVE = Path(__file__).resolve().parents[2]
SOURCE = {'vulkan': (NATIVE / 'mega260/ac_orbis_drm.c', '#include "orbis_split.h"'), 'opengl': (NATIVE / 'launcher-v214/ac_orbis_drm.c', '#include "gpu_demand_memory.h"')}


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)


def source(kind):
    path, include = SOURCE[kind]; t = path.read_text(encoding='utf8')
    t = once(t, include, '#include "orbis_stream_copy.h" /* AliLauncher 2.74 */\n' + include)
    t = once(t, '''              bool eop)
{
   uint32_t i = 0;
   while (i < n) {
      const uint32_t hdr = src[i];
''', '''              bool eop)
{
   uint32_t i = 0;
   /* AliLauncher 2.74: one fast copy out of write-combined memory, then parse ordinary memory. The submit lock guards the
    * buffer, and a chain is always the last packet, so the list it replaces is no longer read. */
   static uint32_t orbis_stream_bounce[ORBIS_FENCE_CB_BYTES / 4] __attribute__((aligned(64)));
   if (n <= ARRAY_SIZE(orbis_stream_bounce)) {
      orbis_stream_copy(orbis_stream_bounce, src, n);
      src = orbis_stream_bounce;
   }
   while (i < n) {
      const uint32_t hdr = src[i];
''')
    return t

