#include "zlib_probe.h"
#include <zlib.h>
#include <string.h>
#include <errno.h>
#include <stdlib.h>

static int raw_roundtrip(const unsigned char* input, unsigned long length) {
    unsigned char compressed[8192], recovered[4096];
    z_stream deflater = {0}, inflater = {0};
    int code = deflateInit2(&deflater, 6, Z_DEFLATED, -MAX_WBITS, 8, Z_DEFAULT_STRATEGY);
    if (code != Z_OK) return EIO;
    deflater.next_in = (Bytef*)input; deflater.avail_in = length;
    deflater.next_out = compressed; deflater.avail_out = sizeof(compressed);
    code = deflate(&deflater, Z_FINISH);
    unsigned long compressed_size = deflater.total_out;
    deflateEnd(&deflater);
    if (code != Z_STREAM_END) return EIO;
    code = inflateInit2(&inflater, -MAX_WBITS);
    if (code != Z_OK) return EIO;
    inflater.next_in = compressed; inflater.avail_in = compressed_size;
    inflater.next_out = recovered; inflater.avail_out = sizeof(recovered);
    code = inflate(&inflater, Z_FINISH);
    int ok = code == Z_STREAM_END && inflater.total_out == length && memcmp(input, recovered, length) == 0;
    inflateEnd(&inflater);
    return ok ? 0 : EIO;
}

int ps4j_zlib_probe(void) {
    unsigned char input[4096], compressed[8192], recovered[4096];
    for (unsigned int i = 0; i < sizeof(input); ++i) input[i] = (unsigned char)((i * 17 + i / 29) & 255);
    unsigned long size = sizeof(compressed), recovered_size = sizeof(recovered);
    if (compress2(compressed, &size, input, sizeof(input), 6) != Z_OK) return EIO;
    if (uncompress(recovered, &recovered_size, compressed, size) != Z_OK || recovered_size != sizeof(input) || memcmp(input, recovered, sizeof(input))) return EIO;
    // Damage the checksum; a decompressor must reject an otherwise valid stream.
    compressed[size - 1] ^= 1;
    recovered_size = sizeof(recovered);
    if (uncompress(recovered, &recovered_size, compressed, size) != Z_DATA_ERROR) return EIO;
    if (crc32(0, (const Bytef*)"123456789", 9) != 0xcbf43926UL) return EIO;
    return raw_roundtrip(input, sizeof(input));
}
