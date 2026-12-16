/* AliLauncher - created and maintained by AliHashemYT.
 * Command lists live in write-combined (GARLIC) memory. An ordinary load there is not cached: every 4 to 16 bytes is its
 * own trip over the bus. The flattener read each packet that way, which cost 3 to 9 ms of every frame in 26.4.
 * MOVNTDQA reads write-combined memory 64 bytes at a time, so the list is first copied to ordinary memory with it. */
#ifndef ORBIS_STREAM_COPY_H
#define ORBIS_STREAM_COPY_H
#include <smmintrin.h>
#include <stdint.h>
#include <string.h>

/* dst: 16-byte aligned ordinary memory with room for n dwords. src: dword aligned. */
__attribute__((target("sse4.1"))) static void
orbis_stream_copy(uint32_t *dst, const uint32_t *src, uint32_t n)
{
   _mm_mfence(); /* streaming loads are weakly ordered; nothing written before this may be missed */
   while (n != 0 && ((uintptr_t)src & 15) != 0) {
      *dst++ = *(const volatile uint32_t *)src++;
      --n;
   }
   while (n >= 16 && ((uintptr_t)src & 63) == 0) {
      __m128i *const s = (__m128i *)(uintptr_t)src;
      const __m128i a = _mm_stream_load_si128(s), b = _mm_stream_load_si128(s + 1);
      const __m128i c = _mm_stream_load_si128(s + 2), d = _mm_stream_load_si128(s + 3);
      _mm_storeu_si128((__m128i *)dst, a);
      _mm_storeu_si128((__m128i *)dst + 1, b);
      _mm_storeu_si128((__m128i *)dst + 2, c);
      _mm_storeu_si128((__m128i *)dst + 3, d);
      src += 16;
      dst += 16;
      n -= 16;
   }
   while (n >= 4) {
      _mm_storeu_si128((__m128i *)dst, _mm_stream_load_si128((__m128i *)(uintptr_t)src));
      src += 4;
      dst += 4;
      n -= 4;
      if (n >= 16 && ((uintptr_t)src & 63) == 0) { /* reached a line boundary: back to whole lines */
         orbis_stream_copy(dst, src, n);
         return;
      }
   }
   while (n-- != 0)
      *dst++ = *(const volatile uint32_t *)src++;
}
#endif
