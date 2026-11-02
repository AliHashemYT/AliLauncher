#pragma once
#ifdef __cplusplus
extern "C" {
#endif
// Returns zero only after real DEFLATE roundtrips and corrupt-stream rejection.
int ps4j_zlib_probe(void);
#ifdef __cplusplus
}
#endif
