"""Derive the 2.61 present code from the delivered native/minecraft-c1-v176/wsi_orbis.c.

2.60 on the PS4: Minecraft 26.3 reached its menus and the DualShock moved a virtual mouse (clicks landed),
but no pointer was visible. SDL's Orbis video driver has no cursor and nothing else draws one, so the
menus had to be used blind.

This adds a software cursor at present time: once the GPU has finished the frame and just before the flip,
a 12x19 arrow (black outline, white fill) is written into the scan-out image at the SDL mouse position.
The position comes from an optional hook, ali263_cursor_query, defined in the 26.3 game's own graphics
unit. It reports nothing while Minecraft has captured the mouse (relative mode, in game) or hidden the
cursor. The hook is a weak reference, so any other executable that links this archive draws nothing.
"""
from pathlib import Path
import hashlib
import re

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[0] / 'minecraft-c1-v176/wsi_orbis.c'

CURSOR = r'''
/* AliLauncher 2.61: software cursor. See native/mega261/patch_wsi.py. */
extern int ali263_cursor_query(uint32_t width, uint32_t height, int32_t *x, int32_t *y) __attribute__((weak));

static void
wsi_orbis_draw_cursor(uint8_t *fb, uint32_t pitch, uint32_t width, uint32_t height)
{
   static const char *const arrow[] = {
      "X",            "XX",           "X.X",          "X..X",         "X...X",        "X....X",
      "X.....X",      "X......X",     "X.......X",    "X........X",   "X.........X",  "X..........X",
      "X......XXXXX", "X...X..X",     "X..XX..X",     "X.X  X..X",    "XX   X..X",    "X     X..X",
      "      XXX",
   };
   int32_t cx = 0, cy = 0;
   if (fb == NULL || ali263_cursor_query == NULL || !ali263_cursor_query(width, height, &cx, &cy))
      return;
   const int32_t scale = height >= 1000 ? 2 : 1;
   for (int32_t row = 0; row < (int32_t)(sizeof(arrow) / sizeof(arrow[0])); row++) {
      const char *const line = arrow[row];
      for (int32_t col = 0; line[col] != '\0'; col++) {
         const char c = line[col];
         if (c != 'X' && c != '.')
            continue;
         const uint32_t colour = c == 'X' ? 0xFF000000u : 0xFFFFFFFFu;
         for (int32_t sy = 0; sy < scale; sy++) {
            const int32_t y = cy + row * scale + sy;
            if (y < 0 || y >= (int32_t)height)
               continue;
            uint32_t *const px = (uint32_t *)(fb + (size_t)y * pitch);
            for (int32_t sx = 0; sx < scale; sx++) {
               const int32_t x = cx + col * scale + sx;
               if (x >= 0 && x < (int32_t)width)
                  px[x] = colour;
            }
         }
      }
   }
}

'''

EDITS = [
    None,
    ('   wsi_orbis_frame_stats(src, so->width, so->height, src_pitch);\n',
     '   /* AliLauncher 2.61: the pointer, drawn into what is about to be shown. */\n'
     '   wsi_orbis_draw_cursor(dst, dst_pitch, so->width, so->height);\n\n'
     '   wsi_orbis_frame_stats(src, so->width, so->height, src_pitch);\n'),
]


def main():
    text = SOURCE.read_bytes().decode('utf-8')
    # 1. the drawing helper, in front of wsi_orbis_frame_stats (the present code's first helper)
    anchor = re.compile(r'\r?\nstatic void\r?\nwsi_orbis_frame_stats\(const uint8_t \*fb')
    hits = anchor.findall(text)
    assert len(hits) == 1, len(hits)
    m = anchor.search(text)
    text = text[:m.start()] + CURSOR.replace('\n', '\r\n') + text[m.start():]
    # 2. the call before frame stats
    old, new = EDITS[1]
    p = re.compile(r'\r?\n'.join(re.escape(x) for x in old.split('\n')))
    hits = p.findall(text)
    assert len(hits) == 1, len(hits)
    eol = '\r\n' if '\r\n' in hits[0] else '\n'
    text = p.sub(lambda m: new.replace('\n', eol), text, count=1)
    out = HERE / 'wsi_orbis.c'
    out.write_bytes(text.encode('utf-8'))
    print(out, hashlib.sha256(text.encode('utf-8')).hexdigest())


if __name__ == '__main__':
    main()
